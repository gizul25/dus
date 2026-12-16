export function timeDiffFormattedString(diffDateMs: number): string {
    const time = {
        seconds: Math.floor(diffDateMs / 1000) % 60,
        minutes: Math.floor(diffDateMs / 1000 / 60) % 60,
        hours: Math.floor(diffDateMs / 1000 / 60 / 60)
    };
    time.seconds = time.seconds.toString().padStart(2, '0');
    time.minutes = time.minutes.toString().padStart(2, '0');
    time.hours = time.hours > 0 ? time.hours.toString() : null;
    const timeStr =
        time.hours > 0
            ? `${time.hours}:${time.minutes}:${time.seconds}`
            : `${time.minutes}:${time.seconds}`;
    return timeStr;
}