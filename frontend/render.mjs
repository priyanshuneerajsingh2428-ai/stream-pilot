import { build } from "vite";
await build({
  configFile: false,
  build: {
    emptyOutDir: false,
    lib: {
      entry: "src/host.ts",
      name: "Presenter",
      formats: ["iife"],
      fileName: () => "presenter.js",
    },
  },
});
