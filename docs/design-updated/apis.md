User tests:

GET /api/user/
GET /api/user/{id}
POST /api/user/
PUT /api/user/{id}
DELETE /api/user/{id}
POST /api/user/auth/login
POST /api/user/auth/logout
POST /api/user/auth/update_password

GET /api/websocket_connection/{id}
POST /api/websocket_connection/
(services only) POST /api/websocket_connection/{id}
(services only) DELETE /api/websocket_connection
(services only) POST /api/websocket_connection/{id}

GET /api/desk/?offset={}&limit={}
GET /api/desk/{id}
GET /api/desk/full/{id}
POST /api/desk
PUT /api/desk/{id}
DELETE /api/desk/{id}
POST /api/desk/manual_desk_height
POST /api/desk/new_desk_profile
POST /api/desk/desk_profile_autocorrection
GET /api/desk/category
GET /api/desk/category/{id}
POST /api/desk/category
DELETE /api/desk/category/{id}

GET /api/desk_session/?offset={}&limit={}
GET /api/desk_session/{id}
GET /api/desk_session/user/{id}
POST /api/desk_session/{id}/status
POST /api/desk_session/check_in
POST /api/desk_session/{id}/check_out
POST /api/desk_session/user/{id}/check_out
POST /api/desk_session/desk/{id}/check_out
GET /api/desk_session/config
POST /api/desk_session/config

GET /api/desk_profile/user/{id}?offset={}&limit={}
GET /api/desk_profile/{id}
POST /api/desk_profile
PUT /api/desk_profile/{id}
DELETE /api/desk_profile/{id}


/api/health_reminder/
/api/desk_issue/
/api/pico_peripherals/
/api/pico_environmental_data_ingestion/
/api/desk_data_ingestion/
/api/frontend_telemetry/
/api/timer/
/api/statistics/
/api/office_map/