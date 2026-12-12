export type RealtimeDeskAPIData = {
    id: string;
    desk_id: string;
    timestamp: string;
    desk_height_mm: number;
    speed_mms: number;
};

export type RealtimeDeskAPIDataJson = {
    _id: string;
    desk_id: string;
    timestamp: string;
    desk_height_mm: number;
    speed_mms: number;
};

function deserializeRealtimeDeskAPIData(desk: RealtimeDeskAPIDataJson): RealtimeDeskAPIData {
    return {
        id: desk._id,
        ...desk
    }
}

export async function getLatestRealtimeDeskData(id: string): Promise<RealtimeDeskAPIData> {
    const res = await fetch(`/api/desk-data-ingestion/${id}/realtime/latest`);
    const json = await res.json();
    const desk = deserializeRealtimeDeskAPIData(json);
    return desk;
}