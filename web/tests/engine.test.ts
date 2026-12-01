import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { DEFAULTS, makeLayout } from '../src/layout.ts';
import type { Size } from '../src/layout.ts';
import { grayPixels } from '../src/enhance.ts';

type Tile = [number, number, number, number, [number, number, number]];
type Probe = [number, number, number];
const shared = JSON.parse(readFileSync(new URL('../../tests/fixtures/print-rules.json', import.meta.url), 'utf8')) as {
  layout: { name: string; sizes: Size[]; orientation: string }[];
  tones: { name: string; width: number; height: number; background: [number, number, number]; tiles: Tile[]; probes: Probe[] }[];
};

for (const scene of shared.layout) test(scene.name, () => {
  const layout = makeLayout(DEFAULTS, scene.sizes);
  assert.equal(layout.orientation, scene.orientation);
  for (const [n, source] of scene.sizes.entries()) {
    const rect = layout.place(n % DEFAULTS.nup, source);
    assert.ok(Math.abs(rect.width / rect.height - source.width / source.height) <= 1e-10);
    assert.ok(rect.x >= 0 && rect.y >= 0);
    assert.ok(rect.x + rect.width <= layout.size.width && rect.y + rect.height <= layout.size.height);
  }
});

for (const scene of shared.tones) test(scene.name, () => {
  const { width, height, background, tiles, probes } = scene;
  const rgba = new Uint8ClampedArray(width * height * 4);
  for (let i = 0; i < width * height; i++) rgba.set([...background, 255], i * 4);
  for (const [x, y, w, h, color] of tiles) {
    for (let row = y; row < y + h; row++) for (let col = x; col < x + w; col++) {
      rgba.set([...color, 255], (row * width + col) * 4);
    }
  }
  const gray = grayPixels(rgba, width, height, 300, 1, 1, true);
  for (const [x, y, expected] of probes) {
    assert.ok(Math.abs(gray[y * width + x] - expected) <= 2, `(${x},${y}): ${gray[y * width + x]} vs ${expected}`);
  }
});

test('impossible spacing is rejected', () => {
  assert.throws(() => makeLayout({ ...DEFAULTS, margin: 150 }, []), /spacing/);
});
