import expo from "eslint-config-expo/flat.js";
import { defineConfig, globalIgnores } from "eslint/config";

export default defineConfig([globalIgnores(["dist/", "web-build/", ".expo/", "ios/", "android/"]), ...expo]);
