import type { Lesson } from "./lessons";
import type { PracticeProfile } from "./state";

const recommendations = new Map([
  ["weather-station", ["lighting", "refraction", "material"]],
  ["ferry-landing", ["reflection", "material", "fog"]],
  ["glasshouse", ["pose", "refraction", "ggx"]],
  ["night-market", ["bloom", "material", "grain"]],
  ["puppet-yard", ["pose", "focus", "smoke"]],
]);

export function lessonMenu(available: readonly Lesson[], practice?: PracticeProfile) {
  const start = practice?.start;
  const entry = start === "Night window" ? "bloom" : start === "Overview" ? "spaces" : "refraction";
  const picks = recommendations.get(practice?.kit ?? "") ?? ["refraction", "lighting", "reflection"];
  const ids = new Set([entry, ...picks]);
  const recommended = Array.from(ids).flatMap(id => available.filter(item => item.id === id)).slice(0, 3);
  const ordered = [...recommended, ...available.filter(item => !recommended.includes(item))];
  return { entry, ordered, group: (item: Lesson) => recommended.includes(item) ? "Recommended here" : item.group };
}

const published = import.meta.env.MODE === "pages";
const gallery = published ? "./scenes/" : "/mill-assets/scene-gallery/";
export function scenePath(requested: string | null) {
  if (!published) return requested ?? undefined;
  const slug = requested ?? "puppet-yard";
  if (!recommendations.has(slug)) throw new Error("Unknown scene. Choose a scene from Scenes.");
  return gallery + slug + "/overview.json.gz.bin";
}
type Choice = { slug: string; title: string };

function validChoice(value: unknown): value is Choice {
  return typeof value === "object" && value !== null && "slug" in value && "title" in value &&
    typeof value.slug === "string" && recommendations.has(value.slug) && typeof value.title === "string";
}

// Resolve optional local assets only when the picker opens. A standalone mill
// or an authored-only install can work without the other library.
async function choices() {
  const kits = fetch(gallery + "scenes.json").then(async response => {
    const data: unknown = response.ok ? await response.json() : [];
    return Array.isArray(data) ? data.filter(validChoice) : [];
  }).catch(() => []);
  if (published) return kits;
  const mill = await fetch("/mill-assets/scene.json", { method: "HEAD" }).then(r => r.ok).catch(() => false);
  return [...(mill ? [{ slug: "mill", title: "Original mill" }] : []), ...await kits];
}

export function bindPicker(open: HTMLButtonElement, dialog: HTMLDialogElement, list: HTMLElement) {
  let loaded = false;
  open.onclick = async () => {
    dialog.showModal();
    if (loaded) return;
    list.textContent = "Finding scenes…";
    const scenes = await choices();
    if (!scenes.length) {
      list.textContent = published ? "Scene list unavailable. Close and reopen Scenes to retry." :
        "No local scenes found. Prepare the scene gallery or convert the original mill, then reopen Scenes.";
      return;
    }
    loaded = true;
    list.replaceChildren(...scenes.map(({ slug, title }) => {
      const link = document.createElement("a");
      const url = new URL(location.href);
      url.hash = "";
      url.searchParams.delete("lesson");
      if (slug === "mill") url.searchParams.delete("scene");
      else url.searchParams.set("scene", published ? slug : gallery + slug + "/overview.json");
      link.href = url.href;
      const image = document.createElement("img");
      image.alt = "";
      image.onerror = () => image.remove();
      image.src = published ? "../views/" + slug + ".webp" :
        gallery + "captures/" + (slug === "mill" ? "original-mill" : slug + "-overview") + ".png";
      link.append(image, title);
      return link;
    }));
  };
}
