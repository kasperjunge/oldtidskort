import "maplibre-gl/dist/maplibre-gl.css";
import "./app.css";
import { hydrate, mount } from "svelte";
import App from "./App.svelte";

// The production build prerenders the app into index.html (see vite.config.ts);
// the dev server serves an empty body.
const target = document.body;
const app = target.querySelector("main") ? hydrate(App, { target }) : mount(App, { target });

export default app;
