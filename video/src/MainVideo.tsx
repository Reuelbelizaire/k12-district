import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile} from 'remotion';
import {C} from './theme';
import {Overlays} from './components/Overlays';
import {SceneHook} from './scenes/SceneHook';
import {SceneArchitecture} from './scenes/SceneArchitecture';
import {SceneLiveDemo} from './scenes/SceneLiveDemo';
import {SceneOutro} from './scenes/SceneOutro';
import {AUDIO_FILE, AUDIO_READY, SCENES} from './config';

/**
 * Hard frame budget, no overlap: each scene owns an exact window so the
 * 1800-frame (60.0s) runtime can never drift. Scene-to-scene continuity comes
 * from each scene's own fade-out plus the shared backdrop/bloom.
 */
export const MainVideo: React.FC = () => {
  return (
    <AbsoluteFill style={{backgroundColor: C.obsidian}}>
      <Sequence from={SCENES.hook.from} durationInFrames={SCENES.hook.duration}>
        <SceneHook />
      </Sequence>

      <Sequence from={SCENES.architecture.from} durationInFrames={SCENES.architecture.duration}>
        <SceneArchitecture />
      </Sequence>

      <Sequence from={SCENES.liveDemo.from} durationInFrames={SCENES.liveDemo.duration}>
        <SceneLiveDemo />
      </Sequence>

      <Sequence from={SCENES.outro.from} durationInFrames={SCENES.outro.duration}>
        <SceneOutro />
      </Sequence>

      {/* Global finishing pass */}
      <Overlays />

      {/* Narrated mix (VO + score) built by video/audio/build_audio.py */}
      {AUDIO_READY ? <Audio src={staticFile(AUDIO_FILE)} volume={1} /> : null}
    </AbsoluteFill>
  );
};
