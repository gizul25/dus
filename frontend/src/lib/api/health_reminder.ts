export type HealthReminderPreferences = {
    id: string;
    userId: string;
    isEnabled: boolean;
    sitDuration: number;
    standDuration: number;
    warningDurationS: number;
    mainSittingProfileId: string | null;
    mainStandingProfileId: string | null;
    middleDeskHeightThreshold: number | null;
    isAutomatic: boolean;
};

export type HealthReminderPreferencesJson = {
    _id: string;
    user_id: string;
    is_enabled: boolean;
    sit_duration: number;
    stand_duration: number;
    warning_duration_s: number;
    main_sitting_profile_id: string | null;
    main_standing_profile_id: string | null;
    middle_desk_height_threshold: number | null;
    is_automatic: boolean;
};

export type HealthReminderPreferencesUpdate = {
    isEnabled: boolean;
    sitDuration: number;
    standDuration: number;
    warningDurationS: number;
    isAutomatic: boolean;
};

export type HealthReminderPreferencesUpdateJson = {
    is_enabled: boolean;
    sit_duration: number;
    stand_duration: number;
    warning_duration_s: number;
    is_automatic: boolean;
};

export type HealthReminder = {
    id: string;
    deskSessionId: string;
    lastUnpausedAt: string;
    timeDurationMs: number;
    timeElapsedBeforePauseMs: number;
    isPaused: boolean;
    isAwayPaused: boolean;
    isUserPaused: boolean;
    nextProfileName: string;
};

export type HealthReminderJson = {
    _id: string;
    desk_session_id: string;
    last_unpaused_at: string;
    time_duration_ms: number;
    time_elapsed_before_pause_ms: number;
    is_paused: boolean;
    is_away_paused: boolean;
    is_user_paused: boolean;
    next_profile_name: string;
};

function deserializeHealthReminderPreferences(o: HealthReminderPreferencesJson): HealthReminderPreferences {
    return {
        id: o._id,
        userId: o.user_id,
        isEnabled: o.is_enabled,
        sitDuration: o.sit_duration,
        standDuration: o.stand_duration,
        warningDurationS: o.warning_duration_s,
        mainSittingProfileId: o.main_sitting_profile_id,
        mainStandingProfileId: o.main_standing_profile_id,
        middleDeskHeightThreshold: o.middle_desk_height_threshold,
        isAutomatic: o.is_automatic
    }
}

function serializeHealthReminderPreferencesUpdate(o: HealthReminderPreferencesUpdate): HealthReminderPreferencesUpdateJson {
    return {
        is_enabled: o.isEnabled,
        sit_duration: o.sitDuration,
        stand_duration: o.standDuration,
        warning_duration_s: o.warningDurationS,
        is_automatic: o.isAutomatic
    }
}

function deserializeHealthReminder(o: HealthReminderJson): HealthReminder {
    return {
        id: o._id,
        deskSessionId: o.desk_session_id,
        lastUnpausedAt: o.last_unpaused_at,
        timeDurationMs: o.time_duration_ms,
        timeElapsedBeforePauseMs: o.time_elapsed_before_pause_ms,
        isPaused: o.is_paused,
        isAwayPaused: o.is_away_paused,
        isUserPaused: o.is_user_paused,
        nextProfileName: o.next_profile_name
    }
}

export async function getHealthReminderPreferences(): Promise<HealthReminderPreferences> {
    const res = await fetch(`/api/health-reminder/preferences/user`);
    const json = await res.json();
    const preferences = deserializeHealthReminderPreferences(json);
    return preferences;
}

export async function updateHealthReminderPreferences(preferences: HealthReminderPreferences): Promise<HealthReminderPreferences> {
    const updateBody: HealthReminderPreferencesUpdate = {
        isEnabled: preferences.isEnabled,
        sitDuration: preferences.sitDuration,
        standDuration: preferences.standDuration,
        warningDurationS: preferences.warningDurationS,
        isAutomatic: preferences.isAutomatic
    };
    const updateSerialized = serializeHealthReminderPreferencesUpdate(updateBody)
    const res = await fetch(
        `/api/health-reminder/preferences/user`,
        {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(updateSerialized),
        }
    );
    const json = await res.json();
    const newPreferences = deserializeHealthReminderPreferences(json);
    return newPreferences;
}

export async function getActiveUserHealthReminder(): Promise<HealthReminder | null> {
    const res = await fetch(`/api/health-reminder/reminders/user`);
    if (res.status !== 200) {
        return null
    }
    const json = await res.json();
    const healthReminder = deserializeHealthReminder(json);
    return healthReminder;
}

export async function createUserHealthReminder(): Promise<HealthReminder> {
    const res = await fetch(
        `/api/health-reminder/reminders/user`,
        {
            method: 'POST',
        }
    );
    const json = await res.json();
    const healthReminder = deserializeHealthReminder(json);
    return healthReminder;
}

export async function pauseHealthReminder(id: string, isPaused: boolean): Promise<HealthReminder> {
    const res = await fetch(
        `/api/health-reminder/reminders/${id}/user_pause`,
        {
            method: 'PUT',
            body: isPaused.toString(),
        }
    );
    const json = await res.json();
    const healthReminder = deserializeHealthReminder(json);
    return healthReminder;
}

export async function cancelHealthReminder(id: string): Promise<HealthReminder> {
    const res = await fetch(
        `/api/health-reminder/reminders/${id}/cancel`,
        {
            method: 'PUT',
        }
    );
    const json = await res.json();
    const healthReminder = deserializeHealthReminder(json);
    return healthReminder;
}

export async function extendHealthReminder(id: string, durationS: number): Promise<HealthReminder> {
    const res = await fetch(
        `/api/health-reminder/reminders/${id}/extend`,
        {
            method: 'PUT',
            body: durationS.toString(),
        }
    );
    const json = await res.json();
    const healthReminder = deserializeHealthReminder(json);
    return healthReminder;
}