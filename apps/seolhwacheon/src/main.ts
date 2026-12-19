import Phaser from 'phaser';
import './style.css';
import { Game } from './game';
import { InnScene } from './scene';
import { snowfall } from './snow';
import { Ui } from './ui';

/** 설화천, first test version: docs/seolhwacheon/GAME_PLAN.md, chapter 13. Nothing is saved yet. */
const game = new Game(), scene = new InnScene(game), map = document.getElementById('map')!;
scene.onReady = () => {
  const ui = new Ui(game, scene); scene.onFrame = () => ui.frame();
  snowfall(document.getElementById('snow') as HTMLCanvasElement); document.getElementById('loading')!.remove();
};
new Phaser.Game({ type: Phaser.AUTO, parent: map, backgroundColor: '#dfe9f6', banner: false, audio: { noAudio: true }, input: { mouse: { preventDefaultWheel: true } }, scale: { mode: Phaser.Scale.RESIZE, width: innerWidth, height: innerHeight }, render: { antialias: false, roundPixels: false }, scene: [scene] });
// For trying things out from the browser's console.
if (import.meta.env.DEV) Object.assign(window, { inn: { game, scene } });
