export type Desk = {
    id: string;
    name: string;
    desk_rest_id: string;
    min_height_mm: string;
    max_height_mm: string;
    desk_category_id: string;
};

export type DeskJson = {
    _id: string;
    name: string;
    desk_rest_id: string;
    min_height_mm: string;
    max_height_mm: string;
    desk_category_id: string;
};

function deserializeDesk(desk: DeskJson): Desk {
    return {
        id: desk._id,
        name: desk.name,
        desk_rest_id: desk.desk_rest_id,
        min_height_mm: desk.min_height_mm,
        max_height_mm: desk.max_height_mm,
        desk_category_id: desk.desk_category_id,
    }
}

function serializeDesk(desk: Desk): DeskJson {
    return {
        _id: desk.id,
        name: desk.name,
        desk_rest_id: desk.desk_rest_id,
        min_height_mm: desk.min_height_mm,
        max_height_mm: desk.max_height_mm,
        desk_category_id: desk.desk_category_id,
    }
}

export async function getDesks(): Promise<Desk[]> {
    const res = await fetch("/api/desks/");
    const json = await res.json();
    const desks = json.map((d: DeskJson) => deserializeDesk(d));
    return desks;
}

export async function getDesk(id: string): Promise<Desk> {
    const res = await fetch(`/api/desks/${id}`);
    const json = await res.json();
    const desk = deserializeDesk(json);
    return desk;
}

export async function createDesk(desk: Desk): Promise<string> {
    const body = serializeDesk(desk);
    const res = await fetch(
        `/api/desks/`,
        {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        }
    );
    const json = await res.json();
    return json;
}

export async function updateDesk(desk: Desk): Promise<Desk> {
    const body = serializeDesk(desk);
    const res = await fetch(
        `/api/desks/${desk.id}`,
        {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        }
    );
    const json = await res.json();
    const resDesk = deserializeDesk(json);
    return resDesk;
}

export async function deleteDesk(id: string): Promise<void> {
    await fetch(
        `/api/desks/${id}`,
        {
            method: 'DELETE',
        }
    );
}

export async function setDesiredDeskHeight(id: string, desiredDeskHeight: number): Promise<void> {
    await fetch(
        `/api/desks/${id}/desired_desk_height`,
        {
            method: 'PUT',
            body: desiredDeskHeight.toString(),
        }
    );
}

export async function setDesiredDeskProfile(id: string, desiredDeskProfileId: number): Promise<void> {
    await fetch(
        `/api/desks/${id}/desired_desk_profile`,
        {
            method: 'PUT',
            body: desiredDeskProfileId.toString(),
        }
    );
}