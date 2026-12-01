import React from 'react';
import {registerRoot, Composition} from 'remotion';
import {StageReel} from './StageReel';
import plan from './plan.json';
const Root = () => <Composition id="StageReel" component={StageReel} durationInFrames={plan.total_frames} fps={30} width={1080} height={1920} />;
registerRoot(Root);
