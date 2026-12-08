import {Config} from '@remotion/cli/config';

// MP4 output defaults that keep file size sane for a 60s 1080p30 render.
Config.setVideoImageFormat('jpeg');
Config.setPixelFormat('yuv420p');
Config.setOverwriteOutput(true);

// Chrome's default ANGLE/Swangle renderer handles the CSS 3D transforms
// (perspective + rotateY) used in SceneArchitecture without artifacts.
Config.setChromiumOpenGlRenderer('swangle');
