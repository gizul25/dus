        import datetime
        import json
        import logging
        import uuid
        from datetime import timedelta, timezone

        from aiokafka import AIOKafkaConsumer
        from fastapi import APIRouter, Body, Depends, FastAPI, HTTPException, Request, status
        from pydantic import BaseModel, Field
        from pymongo.asynchronous.database import AsyncDatabase

        from ...dependencies import get_current_admin, get_current_user
        from ..kafka import kafka_consumer_add
        from ..task_handler import TaskHandler

        logger = logging.getLogger(__name__)

        router = APIRouter(prefix="/health-reminder", tags=["health_reminder"])


        DEFAULT_SIT_DURATION = 20
        DEFAULT_STAND_DURATION = 30
        DEFAULT_WARNING_DURATION = 10


        class InvalidModeException(Exception):
            def __init__(self, mode: str):
                super().__init__(f"Invalid mode provided: {mode}")


        class InvalidProfileModeException(Exception):
            def __init__(self, profile_id: str):
                super().__init__(f"Invalid profile ID for mode: {profile_id}")


        class HealthReminder(BaseModel):
            id: str = Field(alias="_id")
            desk_session_id: str
            started_at: datetime.datetime
            # Time elapsed is in ms
            time_elapsed_before_pause: float = 0
            is_paused: bool = False
            is_away_paused: bool = False
            is_user_paused: bool = False
            next_reminder_timer_id: str | None = None
            next_desk_profile_id: str | None = None
            automatic_warning_timer_id: str | None = None
            # TODO: remove, as it is not needed, resolved at runtime from preferences
            is_automatic: bool = False


        class HealthReminderPreferences(BaseModel):
            id: str = Field(alias="_id")
            user_id: str
            is_enabled: bool = True
            sit_duration: int = Field(gt=0)
            stand_duration: int = Field(gt=0)
            warning_duration: int = Field(gt=0)
            main_sitting_profile_id: str | None = None
            main_standing_profile_id: str | None = None
            middle_desk_height_threshold: float | None = None
            is_automatic: bool = False


        class HealthReminderPreferencesUpdate(BaseModel):
            sit_duration: int = Field(gt=0)
            stand_duration: int = Field(gt=0)
            warning_duration: int = Field(gt=0)
            main_sitting_profile_id: str | None = None
            main_standing_profile_id: str | None = None
            is_automatic: bool = False


        async def lifespan_start(app: FastAPI):
            consumer = AIOKafkaConsumer(
                "desk_session_started",
                "timer_triggered",
                group_id="health_reminder",
                bootstrap_servers="kafka:9092",
                retry_backoff_ms=1000,
            )
            await kafka_consumer_add(app, consumer, on_kafka_event)


        async def on_kafka_event(
            app: FastAPI, task_handler: TaskHandler, topic: str, key: bytes, value: bytes
        ):
            match topic:
                case "desk_session_started":
                    session_id = key.decode("utf-8")
                    data = json.loads(value.decode("utf-8"))

                    task_handler.create_task(
                        on_desk_session_started(
                            app, session_id, data["user_id"], data["desk_id"]
                        )
                    )
                case "timer_triggered":
                    timer_id = value.decode("utf-8")
                    ty, reminder = await get_timer_data(app, timer_id)
                    if ty == "reminder":
                        task_handler.create_task(
                            on_next_reminder_timer_triggered(app, reminder)
                        )
                    if ty == "warning":
                        task_handler.create_task(
                            on_automatic_warning_timer_triggered(app, reminder)
                        )
        # TODO: cancel endpoint


        # /all is a bit unconventional, but it is only meant for admins
        @router.get(
            "/preferences/all",
            response_model=list[HealthReminderPreferences],
            dependencies=[Depends(get_current_admin)],
        )
        async def get_all_health_reminder_preferences(
            request: Request, offset: int = 0, limit: int = 100
        ):
            return await db_get_all_health_preferences(request.app.db_async, offset, limit)


        @router.get("/preferences/user", response_model=HealthReminderPreferences)
        async def get_health_reminder_preferences(
            request: Request, current_user: dict = Depends(get_current_user)
        ):
            user_id = current_user["_id"]
            default_preferences = HealthReminderPreferences(
                user_id=user_id,
                sit_duration=DEFAULT_SIT_DURATION,
                stand_duration=DEFAULT_STAND_DURATION,
                warning_duration=DEFAULT_WARNING_DURATION,
            )
            preferences = await db_get_user_health_preferences_or_default(
                request.app.db_async, user_id, default_preferences
            )
            return preferences


        # TODO: update this endpoint to use db_* calls for database for consistency, and async MongoDB
        @router.put("/preferences/user", response_model=HealthReminderPreferences)
        async def update_health_reminder_preferences(
            request: Request,
            profile: HealthReminderPreferencesUpdate,
            current_user: dict = Depends(get_current_user),
        ):
            col = request.app.db_async.health_reminder_preferences
            col_desk = request.app.db_async.desk_profiles

            standing_profile = None
            sitting_profile = None

            if profile.main_standing_profile_id is not None:
                standing_profile = await col_desk.find_one(
                    {"_id": profile.main_standing_profile_id, "user_id": current_user["_id"]}
                )

            if profile.main_sitting_profile_id is not None:
                sitting_profile = await col_desk.find_one(
                    {"_id": profile.main_sitting_profile_id, "user_id": current_user["_id"]}
                )

            if profile.main_standing_profile_id is not None and standing_profile is None:
                raise HTTPException(status_code=404, detail="Standing profile not found")

            if profile.main_sitting_profile_id is not None and sitting_profile is None:
                raise HTTPException(status_code=404, detail="Sitting profile not found")

            middle_height = None
            if standing_profile is not None and sitting_profile is not None:
                sit = sitting_profile["desk_height_mm"]
                stand = standing_profile["desk_height_mm"]

                if stand > sit:
                    middle_height = (sit + stand) / 2
                else:
                    raise HTTPException(
                        status_code=422, detail="Sitting is greater than standing"
                    )

            update_data = profile.model_dump()
            update_data["middle_desk_height_threshold"] = middle_height

            return await db_update_user_health_preferences(
                request.app.db_async,
                current_user["_id"],
                update_data
            )


        # /all is a bit unconventional, but it is only meant for admins
        @router.get(
            "/reminders/all",
            response_model=list[HealthReminder],
            dependencies=[Depends(get_current_admin)],
        )
        async def get_all_health_reminders(request: Request, offset: int = 0, limit: int = 100):
            return await db_get_all_health_reminders(request.app.db_async, offset, limit)


        @router.get("/reminders/user", response_model=HealthReminder)
        async def get_active_user_reminder(
            request: Request,
            current_user: dict = Depends(get_current_user),
        ):
            user_id = current_user["_id"]
            reminder = await db_get_active_user_health_reminder(request.app.db_async, user_id)
            if reminder is None:
                raise HTTPException(404, "Active user health reminder not found")
            return reminder


        @router.get(
            "/reminders/{id}",
            response_model=HealthReminder,
            dependencies=[Depends(get_current_admin)],
        )
        async def get_reminder(
            reminder_id: str,
            request: Request,
        ):
            reminder = await db_get_reminder(request.app.db_async, reminder_id)
            if reminder is None:
                raise HTTPException(404, "Health reminder not found")
            return reminder


        @router.put(
            "/reminders/{id}/user_pause",
            status_code=status.HTTP_204_NO_CONTENT
        )
        async def pause_reminder(
            id: str,
            request: Request,
            current_user: dict = Depends(get_current_user),
            is_paused: bool = Body(...)
        ):
            # TODO: don't forget to validate user
            raise NotImplementedError # TODO


        @router.put(
            "/reminders/{id}/cancel",
            status_code=status.HTTP_204_NO_CONTENT
        )
        async def cancel_reminder(
            id: str,
            request: Request,
            current_user: dict = Depends(get_current_user),
        ):
            # TODO: don't forget to validate user
            raise NotImplementedError # TODO


        async def on_desk_session_started(
            app: FastAPI, session_id: str, user_id: str, desk_id: str
        ):
            return await spawn_health_reminder(app, session_id, user_id, desk_id)


        async def on_next_reminder_timer_triggered(app: FastAPI, reminder: HealthReminder):
            # TODO: reminder not print as neatly. If that's the case, print ID instead
            logger.info(f"on_next_reminder_timer_triggered {reminder}")
            user_id = await get_desk_session_user_id(app, reminder.desk_session_id)
            preferences = await db_get_user_health_preferences(app.db_async, user_id)

            if preferences.is_automatic:
                # If profiles are changed while timer is running, it might return invalid mode
                next_profile_id = reminder.next_desk_profile_id
                next_profile_name = get_profile_name(app, next_profile_id)

                automatic_warning_timer_timestamp = datetime.now(timezone.utc) + timedelta(
                    seconds=preferences.warning_duration
                )
                automatic_warning_timer_id = await create_timer(
                    app, automatic_warning_timer_timestamp
                )

                await send_notification(
                    app,
                    "automatic_reminder_warning",
                    {
                        "message": f"Your health reminder time has passed. Desk will switch to {next_profile_name} profile in {preferences.warning_duration} seconds."
                    },
                )

                await db_set_automatic_warning_timer(
                    app.db_async, reminder.id, automatic_warning_timer_id
                )
            else:
                mode = get_mode_from_profile_id(preferences, reminder.next_desk_profile_id)
                MODE_ACTIONS = {"stand": "stand up", "sit": "sit down"}
                action = MODE_ACTIONS[mode]
                await send_notification(
                    app,
                    "manual_reminder",
                    {"message": f"Your health reminder time has passed. Time to {action}!"},
                )

            await db_clear_next_reminder_timer(app.db_async, reminder.id)
            logger.info(f"reminder timer for {reminder} processed successfully")


        async def on_automatic_warning_timer_triggered(app: FastAPI, reminder: HealthReminder):
            logger.info(f"on_automatic_warning_timer_triggered {reminder}")
            desk_id = await get_desk_session_desk_id(app, reminder.desk_session_id)

            await desk_set_desired_profile(app, desk_id, reminder.next_desk_profile_id)
            await db_clear_next_warning_timer(app.db_async, reminder.id)


        async def on_health_reminder_user_paused(
            app: FastAPI, reminder_id: str, user_paused: bool
        ):
            logger.info(f"on_health_reminder_user_paused {reminder_id}, {user_paused}")
            reminder = await db_get_reminder(app.db_async, reminder_id)
            await db_set_is_user_paused(app.db_async, reminder_id, user_paused)

            old_is_paused = reminder.is_away_paused or reminder.is_user_paused
            new_is_paused = reminder.is_away_paused or user_paused
            if old_is_paused != new_is_paused:
                await on_health_reminder_paused(app, reminder_id, new_is_paused)


        async def on_health_reminder_away_paused(
            app: FastAPI, reminder_id: str, away_paused: bool
        ):
            logger.info(f"on_health_reminder_away_paused {reminder_id}, {away_paused}")
            reminder = await db_get_reminder(app.db_async, reminder_id)
            await db_set_is_away_paused(app.db_async, reminder_id, away_paused)

            old_is_paused = reminder.is_away_paused or reminder.is_user_paused
            new_is_paused = away_paused or reminder.is_user_paused
            if old_is_paused != new_is_paused:
                await on_health_reminder_paused(app, reminder_id, new_is_paused)


        async def on_health_reminder_paused(app: FastAPI, reminder_id: str, is_paused: bool):
            logger.info(f"on_health_reminder_paused {reminder_id}, {is_paused}")

            reminder = await db_get_reminder(app.db_async, reminder_id)
            if reminder.is_paused == is_paused:
                logger.warning(f"duplicate paused call detected {reminder_id} {is_paused}")
                return

            await db_set_is_paused(app.db_async, reminder_id, is_paused)

            # Only regular timer can be stopped, not automatic warning timer
            if is_paused:
                time_elapsed_before_pause = 0  # TODO

                if reminder.next_reminder_timer_id is not None:
                    await delete_timer(app, reminder.next_reminder_timer_id)
                    await db_clear_next_reminder_timer(app.db_async, reminder_id)
            # It will cause issues if called when automatic warning timer is running
            else:
                reminder_timestamp = reminder.started_at + timedelta(
                    milliseconds=time_elapsed_before_pause
                )
                reminder_timer_id = await create_timer(app, reminder_timestamp)
                await db_update_next_reminder_timer(app, reminder_id, reminder_timer_id)


        # Call is idempotent. Cancelling already cancelled task does nothing special.
        async def on_health_reminder_cancelled(app: FastAPI, reminder_id: str):
            await db_clear_all_timers(app.db_async, reminder_id)


        async def spawn_health_reminder(
            app: FastAPI, session_id: str, user_id: str, desk_id: str
        ):
            logger.info(f"spawn_health_reminder {session_id}, {user_id}, {desk_id}")
            preferences = await db_get_user_health_preferences(app.db_async, user_id)

            if not preferences.is_enabled:
                return

            # Always reminder goes, and if has automatic, then automatic warning. After automatic warning timer, automatically goes up.

            next_mode = "sit"  # TODO: probably determine it based on current desk height and middle_desk_height_threshold
            next_timer_duration = get_mode_duration(preferences, next_mode)
            next_desk_profile_id = get_mode_profile_id(preferences, next_mode)

            started_at = datetime.now(timezone.utc)
            reminder_timestamp = started_at + next_timer_duration
            reminder_timer_id = await create_timer(app, reminder_timestamp)

            health_reminder = HealthReminder(
                desk_session_id=session_id,
                started_at=started_at,
                next_reminder_timer_id=reminder_timer_id,
                next_desk_profile_id=next_desk_profile_id,
            )
            reminder_id = await db_create_health_reminder(app.db_async, health_reminder)
            logger.info(f"health reminder {reminder_id} spawned successfully")


        def get_mode_duration(preferences: HealthReminderPreferences, mode: str) -> timedelta:
            if mode == "sit":
                return timedelta(minutes=preferences.sit_duration)
            if mode == "stand":
                return timedelta(minutes=preferences.stand_duration)
            raise InvalidModeException(mode)


        def get_mode_profile_id(preferences: HealthReminderPreferences, mode: str) -> str:
            if mode == "sit":
                return preferences.main_sitting_profile_id
            if mode == "stand":
                return preferences.main_standing_profile_id
            raise InvalidModeException(mode)


        def get_mode_from_profile_id(
            preferences: HealthReminderPreferences, profile_id: str
        ) -> str:
            if profile_id == preferences.main_sitting_profile_id:
                return "sit"
            if profile_id == preferences.main_standing_profile_id:
                return "stand"
            raise InvalidProfileModeException(profile_id)


        async def db_update_user_health_preferences(
            db: AsyncDatabase,
            user_id: str,
            update_data: dict
        ) -> HealthReminderPreferences:
            col = db.health_reminder_preferences

            await col.update_one(
                {"user_id": user_id},
                {
                    "$set": update_data,
                    "$setOnInsert": {"_id":str(uuid.uuid4())}
                },
                upsert=True,
            )

            result = await col.find_one({"user_id": user_id})
            return HealthReminderPreferences.model_validate(result)



        async def db_get_user_health_preferences(
            db: AsyncDatabase,
            user_id: str
        ) -> HealthReminderPreferences:
            col = db.health_reminder_preferences

            result = await col.find_one({"user_id": user_id})

            if result is None:
                raise HTTPException(status_code=404, detail="Preferences not found")

            return HealthReminderPreferences.model_validate(result)


        async def db_get_user_health_preferences_or_default(
            db: AsyncDatabase, user_id: str, default: HealthReminderPreferences
        ) -> HealthReminderPreferences:
            raise NotImplementedError  # TODO


        async def db_get_all_health_preferences(
            db: AsyncDatabase, offset: int, limit: int
        ) -> list[HealthReminderPreferences]:
            raise NotImplementedError  # TODO


        async def db_get_all_health_reminders(
            db: AsyncDatabase, offset: int, limit: int
        ) -> list[HealthReminder]:
            raise NotImplementedError  # TODO


        # Returns ID
        async def db_create_health_reminder(
            db: AsyncDatabase, health_reminder: HealthReminder
        ) -> str:
            raise NotImplementedError  # TODO


        async def db_get_reminder(db: AsyncDatabase, reminder_id: str) -> HealthReminder:
            raise NotImplementedError  # TODO


        async def db_get_active_user_health_reminder(
            db: AsyncDatabase, user_id: str
        ) -> HealthReminder | None:
            raise NotImplementedError  # TODO


        async def db_get_reminder_from_timer(
            db: AsyncDatabase, timer_id: str
        ) -> HealthReminder:
            raise NotImplementedError  # TODO


        async def db_clear_next_reminder_timer(db: AsyncDatabase, reminder_id: str):
            raise NotImplementedError  # TODO


        async def db_clear_next_warning_timer(db: AsyncDatabase, reminder_id: str):
            raise NotImplementedError  # TODO


        async def db_set_automatic_warning_timer(
            db: AsyncDatabase, reminder_id: str, timer_id: str
        ):
            raise NotImplementedError  # TODO


        async def db_set_is_user_paused(
            db: AsyncDatabase, reminder_id: str, is_user_paused: bool
        ):
            raise NotImplementedError  # TODO


        async def db_set_is_away_paused(
            db: AsyncDatabase, reminder_id: str, is_away_paused: bool
        ):
            raise NotImplementedError  # TODO


        async def db_set_is_paused(db: AsyncDatabase, reminder_id: str, is_paused: bool):
            raise NotImplementedError  # TODO


        # This also clears time_elapsed_before_pause to 0
        async def db_update_next_reminder_timer(
            db: AsyncDatabase, reminder_id: str, next_reminder_timer_id: str
        ):
            raise NotImplementedError  # TODO


        async def db_clear_all_timers(db: AsyncDatabase, reminder_id: str):
            raise NotImplementedError  # TODO


        async def create_timer(app: FastAPI, timestamp: datetime):
            raise NotImplementedError  # TODO


        async def delete_timer(app: FastAPI, timer_id: str):
            raise NotImplementedError  # TODO


        async def get_desk_session_user_id(app: FastAPI, desk_session_id: str) -> str:
            raise NotImplementedError  # TODO


        async def get_desk_session_desk_id(app: FastAPI, desk_session_id: str) -> str:
            raise NotImplementedError  # TODO


        # TODO: see desk_data_ingestion.get_timer_data
        async def get_timer_data(app: FastAPI, timer_id: str) -> (str, HealthReminder):
            raise NotImplementedError  # TODO


        async def send_notification(app: FastAPI, ty: str, body: dict):
            raise NotImplementedError  # TODO


        async def get_profile_name(app: FastAPI, profile_id: str) -> str:
            raise NotImplementedError  # TODO


        async def desk_set_desired_profile(app: FastAPI, desk_id: str, profile_id: str):
            raise NotImplementedError  # TODO
