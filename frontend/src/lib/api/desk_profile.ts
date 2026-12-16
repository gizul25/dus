export type DeskProfile = {
    id: string;
    userId: string;
    isDefault: boolean;
    name: string;
    deskHeightMm: number;
};

export type DeskProfileJson = {
    _id: string;
    user_id: string;
    is_default: boolean;
    name: string;
    desk_height_mm: number;
};

export type DeskProfileChange = {
    name: string;
    deskHeightMm: number;
};

export type DeskProfileChangeJson = {
    name: string;
    desk_height_mm: number;
};

function deserializeDeskProfile(profile: DeskProfileJson): DeskProfile {
    return {
        id: profile._id,
        userId: profile.user_id,
        isDefault: profile.is_default,
        name: profile.name,
        deskHeightMm: profile.desk_height_mm,
    }
}

function serializeDeskProfileChange(profile: DeskProfileChange): DeskProfileChangeJson {
    return {
        name: profile.name,
        desk_height_mm: profile.deskHeightMm
    }
}

export async function getDeskProfiles(): Promise<DeskProfile[]> {
    const res = await fetch("/api/desk-profiles/");
    const json = await res.json();
    const desks = json.map((d: DeskProfileJson) => deserializeDeskProfile(d));
    return desks;
}

export async function getDeskProfile(id: string): Promise<DeskProfile> {
    const res = await fetch(`/api/desk-profiles/${id}`);
    const json = await res.json();
    const desk = deserializeDeskProfile(json);
    return desk;
}

export async function createDeskProfile(profile: DeskProfileChange): Promise<string> {
    const body = serializeDeskProfileChange(profile);
    const res = await fetch(
        `/api/desk-profiles/`,
        {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        }
    );
    const json = await res.json();
    return json;
}

export async function updateDeskProfile(id: string, profile: DeskProfileChange): Promise<DeskProfile> {
    const body = serializeDeskProfileChange(profile);
    const res = await fetch(
        `/api/desk-profiles/${id}`,
        {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        }
    );
    const json = await res.json();
    const resDesk = deserializeDeskProfile(json);
    return resDesk;
}

export async function deleteDeskProfile(id: string): Promise<void> {
    await fetch(
        `/api/desk-profiles/${id}`,
        {
            method: 'DELETE',
        }
    );
}
