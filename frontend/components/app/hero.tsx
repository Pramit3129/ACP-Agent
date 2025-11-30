'use client';

interface HeroProps {
    onStartCall: () => void;
}

export function Hero({ onStartCall }: HeroProps) {
    return (
        <div className="flex h-screen w-full flex-col items-center justify-center bg-background text-foreground">
            <div className="text-center space-y-8">
                <h1 className="text-4xl font-bold tracking-tight sm:text-6xl">
                    Voice Shopping Assistant
                </h1>
                <p className="text-lg text-muted-foreground max-w-md mx-auto">
                    Browse our catalog and place orders using just your voice.
                </p>
                <button
                    onClick={onStartCall}
                    className="inline-flex items-center justify-center rounded-md bg-primary px-8 py-3 text-sm font-medium text-primary-foreground shadow transition-colors hover:bg-primary/90 focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
                >
                    Start Shopping
                </button>
            </div>
        </div>
    );
}
