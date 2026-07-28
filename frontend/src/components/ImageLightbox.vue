<script setup>
import { ChevronLeft, ChevronRight, X } from "lucide-vue-next";
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { assetUrl } from "../utils/normalize";

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  images: { type: Array, default: () => [] },
  initialIndex: { type: Number, default: 0 },
});
const emit = defineEmits(["update:modelValue"]);
const activeIndex = ref(0);
const closeButton = ref(null);
let previousOverflow = "";

const activeImage = computed(() => props.images[activeIndex.value] || null);

function normalizedIndex(index) {
  if (!props.images.length) return 0;
  return ((index % props.images.length) + props.images.length) % props.images.length;
}

function close() {
  emit("update:modelValue", false);
}

function move(offset) {
  activeIndex.value = normalizedIndex(activeIndex.value + offset);
}

function onKeydown(event) {
  if (!props.modelValue) return;
  if (event.key === "Escape") close();
  if (event.key === "ArrowLeft" && props.images.length > 1) move(-1);
  if (event.key === "ArrowRight" && props.images.length > 1) move(1);
}

watch(
  () => [props.modelValue, props.initialIndex],
  async ([open, index]) => {
    if (!open) {
      document.body.style.overflow = previousOverflow;
      return;
    }
    activeIndex.value = normalizedIndex(index);
    previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    await nextTick();
    closeButton.value?.focus();
  },
);

watch(
  () => props.images.length,
  () => { activeIndex.value = normalizedIndex(activeIndex.value); },
);

onMounted(() => window.addEventListener("keydown", onKeydown));
onBeforeUnmount(() => {
  window.removeEventListener("keydown", onKeydown);
  document.body.style.overflow = previousOverflow;
});
</script>

<template>
  <Teleport to="body">
    <Transition name="lightbox-fade">
      <div v-if="modelValue && activeImage" class="image-lightbox" role="dialog" aria-modal="true" aria-label="图片预览" @click.self="close">
        <div class="lightbox-toolbar">
          <div class="lightbox-title">
            <strong>{{ activeImage.role || activeImage.source_note_title || "图片预览" }}</strong>
            <span>{{ activeIndex + 1 }} / {{ images.length }}</span>
          </div>
          <button ref="closeButton" class="lightbox-icon-button" title="关闭预览" aria-label="关闭预览" @click="close"><X :size="22" /></button>
        </div>

        <div class="lightbox-stage" @click.self="close">
          <button v-if="images.length > 1" class="lightbox-nav previous" title="上一张" aria-label="上一张" @click="move(-1)"><ChevronLeft :size="28" /></button>
          <img :src="assetUrl(activeImage.image_url)" :alt="activeImage.source_note_title || activeImage.role || '预览图片'" referrerpolicy="no-referrer" />
          <button v-if="images.length > 1" class="lightbox-nav next" title="下一张" aria-label="下一张" @click="move(1)"><ChevronRight :size="28" /></button>
        </div>

        <div class="lightbox-footer">
          <div class="lightbox-caption">
            <strong v-if="activeImage.overlay_text">{{ activeImage.overlay_text }}</strong>
            <span>{{ activeImage.source_note_title || activeImage.caption || "" }}</span>
          </div>
          <div v-if="images.length > 1" class="lightbox-thumbnails" aria-label="图片列表">
            <button v-for="(image, index) in images" :key="image.image_key || image.note_id || image.image_url" :class="{ active: index === activeIndex }" :aria-label="`查看第 ${index + 1} 张图片`" @click="activeIndex = index">
              <img :src="assetUrl(image.image_url)" :alt="image.source_note_title || `第 ${index + 1} 张图片`" referrerpolicy="no-referrer" />
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
