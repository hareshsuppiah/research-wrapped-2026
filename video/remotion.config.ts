/**
 * Note: When using the Node.JS APIs, the config file
 * doesn't apply. Instead, pass options directly to the APIs.
 *
 * All configuration options: https://remotion.dev/docs/config
 */

import { Config } from "@remotion/cli/config";

Config.setRspack(true);
Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.setDefaultPremountInSeconds(2);

// The WebGL contour shader needs a GL renderer. Linux machines often have no usable GPU in
// headless Chrome, so use SwiftShader there (software, slower, but always available).
Config.setChromiumOpenGlRenderer(process.platform === "linux" ? "swangle" : "angle");
