const path = require("node:path");
const { getDefaultConfig } = require("expo/metro-config");

const config = getDefaultConfig(__dirname);
// The call screen's words, the languages and the logo are the website's own files.
const web = path.join(__dirname, "..", "web");
config.watchFolders = [
  ...config.watchFolders,
  path.join(web, "lib"),
  path.join(web, "components", "logo"),
];
module.exports = config;
