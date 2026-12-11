<script lang="ts">
    import { Slider } from "#lib/components/ui/slider/index.js";
    import { Button } from '#lib/components/ui/button/index.js';

    let { isCheckedIn, currentHeight, targetHeight = $bindable() } = $props();
    const minHeight = 60;
    const maxHeight = 135;
</script>

<!-- IDEA (Amber): target might be UI slider, or it might be desired_desk_height_mm. Not sure which one it should be. Can separate as uncommitted UI slider as more grayish color, and committed one (desired) as normal font color (black) -->
<div class="flex flex-col gap-4">
    <div class="flex justify-between">
        <div class="flex-1 text-center">
            <p class="text-sm text-muted-foreground">Current</p>
            <p class="tabular-nums text-2xl font-semibold">{isCheckedIn ? `${currentHeight} cm` : '-'}</p>
        </div>
        <div class="flex-1 text-center">
            <p class="text-sm text-muted-foreground">Target</p>
            <p class="tabular-nums text-2xl font-semibold">{isCheckedIn ? `${targetHeight} cm` : '-'}</p>
        </div>
    </div>
    <div class="px-4">
        <Slider type="single" 
                min={minHeight} 
                max={maxHeight} step={1} 
                bind:value={targetHeight} 
                disabled={!isCheckedIn}
                class={!isCheckedIn ? "[&_[data-slot=slider-range]]:bg-transparent [&_[data-slot=slider-thumb]]" : ""}/>
        <div class="flex justify-between text-xs text-muted-foreground">
            <p>{isCheckedIn ? `${minHeight} cm` : '_'}</p>
            <p>{isCheckedIn ? `${maxHeight} cm` : '_'}</p>
        </div>
    </div>
    
    <Button disabled={!isCheckedIn} 
            class="w-40 self-center"
            variant={isCheckedIn ? "default" : "outline"}>
            Set Height
    </Button>
</div>