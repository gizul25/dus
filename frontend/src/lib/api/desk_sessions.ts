export type DeskSession = {
    id: string;
    user_id: string;
    desk_id: string;
    status: string;
    started_at: string;
    finished_at: string;
    finished_reason: string;
    timeout_notification_at: string;
    timeout_action_at: string;
    timeout_notification_timer_id: string;
    timeout_action_timer_id: string;
    last_activity_at: string;
};

export type DeskSessionJson = {
    _id: string;
    user_id: string;
    desk_id: string;
    status: string;
    started_at: string;
    finished_at: string;
    finished_reason: string;
    timeout_notification_at: string;
    timeout_action_at: string;
    timeout_notification_timer_id: string;
    timeout_action_timer_id: string;
    last_activity_at: string;
};

export type DeskStatus = {
    desk_id: string;
    name: string;
    occupied: boolean;
};

function deserializeDeskSession(desk: DeskSessionJson): DeskSession {
    return {
        id: desk._id,
        ...desk
    }
}

export async function listSessions(): Promise<DeskSession[]> {
    const res = await fetch("/api/desk-sessions/");
    const json = await res.json();
    const desks = json.map((d: DeskSessionJson) => deserializeDeskSession(d));
    return desks;
}

export async function getUserSession(userId: string): Promise<DeskSession | null> {
    const res = await fetch(`/api/desk-sessions/user/${userId}`);
    const json = await res.json();
    if (json === null) {
        return null;
    }
    const desk = deserializeDeskSession(json);
    return desk;
}

export async function getDeskOpenSession(deskId: string): Promise<DeskSession | null> {
    const res = await fetch(`/api/desk-sessions/desk/${deskId}`);
    const json = await res.json();
    if (json === null) {
        return null;
    }
    const desk = deserializeDeskSession(json);
    return desk;
}

export async function getSession(sessionId: string): Promise<DeskSession> {
    const res = await fetch(`/api/desk-sessions/${sessionId}`);
    const json = await res.json();
    const desk = deserializeDeskSession(json);
    return desk;
}

// Might not return anything interesting
export async function checkIn(deskId: string): Promise<DeskSession> {
    const res = await fetch(`/api/desk-sessions/check-in`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ "desk_id": deskId }),
    });
    const json = await res.json();
    const desk = deserializeDeskSession(json);
    return desk;
}

export async function checkOut(sessionId: string): Promise<DeskSession> {
    const res = await fetch(`/api/desk-sessions/${sessionId}/check-out`, {
        method: 'POST'
    });
    const json = await res.json();
    const desk = deserializeDeskSession(json);
    return desk;
}

export async function checkOutDesk(deskId: string): Promise<DeskSession> {
    const res = await fetch(`/api/desk-sessions/desk/${deskId}/check-out`, {
        method: 'POST'
    });
    const json = await res.json();
    const desk = deserializeDeskSession(json);
    return desk;
}

export async function updateStatus(sessionId: string, status: string): Promise<DeskSession> {
    const res = await fetch(`/api/desk-sessions/${sessionId}/status`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ "status": status }),
    });
    const json = await res.json();
    const desk = deserializeDeskSession(json);
    return desk;
}

export async function getDeskStatuses(): Promise<DeskStatus[]> {
    const res = await fetch("/api/desk-sessions/desks/statuses");
    const json = await res.json() as DeskStatus[];
    return json;
}