SERVICE_CALLERS = {
    "user_service": [
        "pico_peripherals_service",
        "health_reminder_service",
        "desk_session_service",
        "desk_profie_service",
        "web_socket_connection_service",
        "desk_issue_service"
    ],

    "health_reminder_service": [
        "pico_peripherals_service"
    ],

    "desk_session_service": [
        "health_reminder_service",
        "pico_peripherals_service",
        "statistics_service",
        "office_map_service"
    ],

    "desk_profile_service": [
        "health_reminder_service",
        "desk_session_service",
        "desk_service"
    ],

    "web_socket_connection_service": [
        "health_reminder_service",
        "desk_service",
        "desk_issue_service",
        "office_map_service"
    ],

    "desk_issue_service": [
        "office_map_service",
        "statisics_service"
    ],

    "timer_service": [
        "health_reminder_service",
        "desk_session_service",
        "desk_data_ingestion_service"
    ],

    
}