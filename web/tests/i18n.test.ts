import assert from 'node:assert/strict';
import test from 'node:test';
import { catalogs, resolveLanguage } from '../src/i18n/index.ts';
import { errorCodes } from '../src/protocol.ts';

test('supported regional languages are detected and an explicit preference wins', () => {
  assert.equal(resolveLanguage(null, ['en-GB', 'zh-CN']), 'en');
  assert.equal(resolveLanguage(null, ['ja-JP', 'zh-Hant-TW', 'en-US']), 'zh');
  assert.equal(resolveLanguage(null, ['ja-JP']), 'en');
  assert.equal(resolveLanguage('invalid', ['zh-CN']), 'zh');
  assert.equal(resolveLanguage('en', ['zh-CN']), 'en');
});

test('every catalog covers the same interface and worker errors', () => {
  for (const catalog of Object.values(catalogs)) {
    assert.deepEqual(Object.keys(catalog).sort(), Object.keys(catalogs.en).sort());
    assert.ok(errorCodes.every(key => catalog[key].trim().length > 0));
    assert.equal(catalog.helpSteps.length, catalogs.en.helpSteps.length);
  }
});
