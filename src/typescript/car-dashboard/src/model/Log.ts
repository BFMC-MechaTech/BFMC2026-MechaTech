export interface Log {
    timestamp: string;
    level: string;
    threadName: string;
    fullStackPath: string[];
    message: string;
}