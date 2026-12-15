export type HealthReminderPreferences = {
    id: string;
    userId: string;
    isEnabled: boolean;
    sitDuration: number;
    standDuration: number;
    warningDuration: number;
    mainSittingProfileId: string | null;
    mainStandingProfileId: string | null;
    middleDeskHeightThreshold: number | null;
    isAutomatic: boolean;
};

export type HealthReminderPreferencesUpdate = {
    isEnabled: boolean;
    sitDuration: number;
    standDuration: number;
    warningDuration: number;
    mainSittingProfileId: string | null;
    mainStandingProfileId: string | null;
    isAutomatic: boolean;
};

export type HealthReminder = {
    id: string;
    deskSessionId: string;
    startedAt: string;
    endsAt: string;
    timeElapsedBeforePause: number;
    isPaused: boolean;
    isAwayPaused: boolean;
    isUserPaused: boolean;
    nextProfileName: string;
};

export async function getHealthReminderPreferences(): Promise<HealthReminderPreferences> {
    const preferences = {
        id: '123123',
        userId: 'current',
        isEnabled: true,
        sitDuration: 20,
        standDuration: 30,
        warningDuration: 60,
        mainSittingProfileId: "1",
        mainStandingProfileId: "2",
        middleDeskHeightThreshold: null,
        isAutomatic: true
    };
    return new Promise((resolve) => {
        resolve(preferences)
    });
}

export async function updateHealthReminderPreferences(preferences: HealthReminderPreferences): Promise<HealthReminderPreferences> {
    const updateBody: HealthReminderPreferencesUpdate = {
        isEnabled: preferences.isEnabled,
        sitDuration: preferences.sitDuration,
        standDuration: preferences.standDuration,
        warningDuration: preferences.warningDuration,
        mainSittingProfileId: preferences.mainSittingProfileId,
        mainStandingProfileId: preferences.mainStandingProfileId,
        isAutomatic: preferences.isAutomatic
    };
    return new Promise((resolve) => {
        resolve(preferences)
    });
}

export async function getActiveUserHealthReminder(): Promise<HealthReminder> {
    const reminder = {
        id: "123123",
        deskSessionId: "456789",
        startedAt: "2026-12-14T14:26:49.667863Z",
        endsAt: "2026-12-14T15:26:49.667863Z",
        timeElapsedBeforePause: 0,
        isPaused: false,
        isAwayPaused: false,
        isUserPaused: false,
        nextProfileName: "Sitting"
    };
    return new Promise((resolve) => {
        resolve(reminder)
    });
}

export async function cancelHealthReminder(id: string): Promise<void> {
    return new Promise((resolve) => {
        resolve()
    });
}

export async function pauseHealthReminder(id: string, isPaused: boolean): Promise<HealthReminder> {
    const reminder = {
        id: "123123",
        deskSessionId: "456789",
        startedAt: "2026-12-15T14:26:49.667863Z",
        endsAt: "2026-12-15T15:26:49.667863Z",
        timeElapsedBeforePause: 300,
        isPaused: true,
        isAwayPaused: false,
        isUserPaused: true,
        nextProfileName: "Sitting"
    };
    return new Promise((resolve) => {
        resolve(reminder)
    });
}

export async function extendHealthReminder(id: string, durationS: number): Promise<HealthReminder> {
    const reminder = {
        id: "123123",
        deskSessionId: "456789",
        startedAt: "2026-12-15T14:26:49.667863Z",
        endsAt: "2026-12-15T15:31:49.667863Z",
        timeElapsedBeforePause: 0,
        isPaused: false,
        isAwayPaused: false,
        isUserPaused: false,
        nextProfileName: "Sitting"
    };
    return new Promise((resolve) => {
        resolve(reminder)
    });
}