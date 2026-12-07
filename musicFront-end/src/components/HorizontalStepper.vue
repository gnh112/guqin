<script setup>
import { computed } from "vue";

const props = defineProps({
  pipelineStatus: { type: String, required: true },
  activeTab: { type: String, required: true },
});

const emit = defineEmits(["update:activeTab"]);

const steps = [
  { id: "cv", label: "Visual extraction", sub: "YOLO" },
  { id: "topology", label: "Topology", sub: "Assembly" },
  { id: "llm", label: "Music reasoning", sub: "LLM" },
  { id: "xml", label: "Rendering", sub: "MusicXML" },
];

const statusWeight = {
  idle: -1,
  uploading: -1,
  cv: 0,
  topology: 1,
  llm: 2,
  xml: 3,
  success: 4,
  error: -1,
};

const currentWeight = computed(() => statusWeight[props.pipelineStatus] ?? -1);

const isStepUnlocked = (index) => currentWeight.value >= index;

const getStepState = (index) => {
  if (currentWeight.value > index) return "done";
  if (currentWeight.value === index) return "active";
  return "pending";
};

const handleStepClick = (index, stepId) => {
  if (isStepUnlocked(index)) {
    emit("update:activeTab", stepId);
  }
};
</script>

<template>
  <div class="stepper">
    <div class="stepper-track">
      <div
        class="stepper-progress"
        :style="{
          width:
            currentWeight >= 0
              ? `${(Math.min(currentWeight, 3) / 3) * 100}%`
              : '0%',
        }"
      />
    </div>

    <button
      v-for="(step, index) in steps"
      :key="step.id"
      class="stepper-item"
      :class="[
        `is-${getStepState(index)}`,
        {
          'is-current': activeTab === step.id,
          'is-locked': !isStepUnlocked(index),
        },
      ]"
      :disabled="!isStepUnlocked(index)"
      @click="handleStepClick(index, step.id)"
    >
      <span class="stepper-circle">
        <template v-if="getStepState(index) === 'done'">✓</template>
        <template v-else>{{ index + 1 }}</template>
      </span>
      <span class="stepper-label">{{ step.label }}</span>
      <span class="stepper-sub">{{ step.sub }}</span>
    </button>
  </div>
</template>

<style scoped>
.stepper {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  position: relative;
  padding: 14px 24px 10px;
  gap: 8px;
}

.stepper-track {
  position: absolute;
  top: 28px;
  left: 40px;
  right: 40px;
  height: 1px;
  background: var(--border);
  z-index: 0;
}

.stepper-progress {
  height: 100%;
  background: var(--accent);
  transition: width 0.3s ease;
}

.stepper-item {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  background: none;
  border: none;
  padding: 0;
  cursor: pointer;
  font-family: var(--font-ui);
  min-width: 90px;
  flex: 1;
}

.stepper-item.is-locked {
  cursor: not-allowed;
  opacity: 0.45;
}

.stepper-circle {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
  border: 1px solid var(--border-strong);
  background: var(--bg);
  color: var(--text-muted);
  transition:
    background-color 0.15s,
    border-color 0.15s,
    color 0.15s;
}

.stepper-item.is-active .stepper-circle {
  border: 2px solid var(--accent);
  color: var(--accent);
  background: var(--accent-soft);
}

.stepper-item.is-current .stepper-circle {
  border: 2px solid var(--accent);
  color: var(--accent);
  background: var(--accent-soft);
}

.stepper-item.is-done .stepper-circle {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
}

.stepper-label {
  font-size: 12px;
  color: var(--text-muted);
  text-align: center;
  line-height: 1.25;
  margin-top: 2px;
}

.stepper-item.is-active .stepper-label,
.stepper-item.is-done .stepper-label {
  color: var(--text);
  font-weight: 600;
}

.stepper-sub {
  font-size: 10px;
  font-family: var(--font-mono);
  color: var(--text-faint);
  text-align: center;
  text-transform: uppercase;
  letter-spacing: 0.3px;
}

@media (max-width: 700px) {
  .stepper {
    padding: 12px 8px 8px;
  }
  .stepper-track {
    left: 24px;
    right: 24px;
  }
  .stepper-label {
    font-size: 11px;
  }
  .stepper-sub {
    display: none;
  }
}
</style>
