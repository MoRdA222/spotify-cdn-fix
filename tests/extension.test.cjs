const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const code = fs.readFileSync(require('node:path').join(__dirname, '../src/spotify-cdn-fix.js'), 'utf8');
function setup() {
  class Element {
    constructor(tagName = 'DIV') { this.tagName = tagName; this.attrs = {}; this.nodeType = 1; }
    setAttribute(n, v) { this.attrs[n] = String(v); }
    getAttribute(n) { return this.attrs[n] ?? null; }
    removeAttribute(n) { delete this.attrs[n]; }
    matches() { return ['IMG','SOURCE'].includes(this.tagName) || !!this.attrs.style; }
    querySelectorAll() { return []; }
  }
  class Image extends Element {
    constructor() { super('IMG'); }
    set src(v) { this.attrs.src = v; }
    get src() { return this.attrs.src; }
    set srcset(v) { this.attrs.srcset = v; }
    get srcset() { return this.attrs.srcset; }
  }
  const events = {};
  const context = { window: {}, Element, HTMLImageElement: Image, URL, console: { info(){}, table(){} },
    document: { documentElement: new Element(), addEventListener(n, fn){ events[n] = fn; } },
    MutationObserver: class { constructor(fn){ context.mutate=fn; } observe(){} } };
  vm.runInNewContext(code, context);
  return { ...context, Image, events, stats: context.window.spotifyCdnFix.stats };
}
const original = 'https://i.scdn.co/image/abc?foo=1';
const primary = 'https://image-cdn-ak.spotifycdn.com/image/abc?foo=1';
const fallback = 'https://image-cdn-fa.spotifycdn.com/image/abc?foo=1';
test('src rewritten synchronously with path and query preserved', () => {
  const { Image, stats } = setup(); const img = new Image(); img.src = original;
  assert.equal(img.src, primary); assert.equal(stats.replaced, 1);
});
test('srcset and setAttribute rewrite only artwork domain', () => {
  const { Image, Element } = setup(); const img = new Image();
  img.srcset = original + ' 1x, https://other.test/image/x 2x';
  assert.equal(img.srcset, primary + ' 1x, https://other.test/image/x 2x');
  const div = new Element(); div.setAttribute('style','background-image:url(' + original + ')');
  assert.equal(div.getAttribute('style'),'background-image:url(' + primary + ')');
  img.src = 'https://i.scdn.co/not-image/abc'; assert.equal(img.src,'https://i.scdn.co/not-image/abc');
  img.src = 'https://i.scdn.co.evil.test/image/abc'; assert.equal(img.src,'https://i.scdn.co.evil.test/image/abc');
});
test('fallback once and track error/load events', () => {
  const { Image, events, stats } = setup(); const img = new Image(); img.src = original;
  events.error({target:img}); assert.equal(img.src,fallback); assert.equal(stats.fallback,1);
  events.error({target:img}); events.error({target:img}); assert.equal(stats.errors,1);
  events.load({target:img}); assert.equal(stats.loaded,1);
});
test('observer fixes bypassed native assignments without double counting', () => {
  const { Image, mutate, stats } = setup(); const img = new Image(); img.attrs.src = original;
  mutate([{type:'attributes',target:img}]); mutate([{type:'attributes',target:img}]);
  assert.equal(img.src,primary); assert.equal(stats.replaced,1);
});

const artworkId = 'ab67616d00001e02ff9ca10b55ce82ae553c8228';
const nativeImage = 'spotify:image:' + artworkId;
const alternateImage = 'https://image-cdn-ak.spotifycdn.com/image/' + artworkId;
test('internal Spotify image URI rewritten before src assignment', () => {
  const { Image, stats } = setup(); const img = new Image();
  img.src = nativeImage;
  assert.equal(img.src, alternateImage);
  assert.equal(stats.nativeReplaced, 1);
  assert.equal(stats.replaced, 1);
});
test('internal image URI works in srcset, attribute and CSS paths', () => {
  const { Image, Element, stats } = setup(); const img = new Image();
  img.srcset = nativeImage + ' 1x, ' + nativeImage + ' 2x';
  assert.equal(img.srcset, alternateImage + ' 1x, ' + alternateImage + ' 2x');
  img.setAttribute('src', nativeImage);
  assert.equal(img.getAttribute('src'), alternateImage);
  const div = new Element();
  div.setAttribute('style', 'background-image:url("' + nativeImage + '")');
  assert.equal(div.getAttribute('style'), 'background-image:url("' + alternateImage + '")');
  assert.equal(stats.nativeReplaced, 4);
});
test('observer catches internal image URIs and does not rewrite twice', () => {
  const { Image, mutate, stats } = setup(); const img = new Image();
  img.attrs.src = nativeImage;
  mutate([{type:'attributes',target:img}]);
  mutate([{type:'attributes',target:img}]);
  assert.equal(img.src, alternateImage);
  assert.equal(stats.nativeReplaced, 1);
});
test('leave non-image Spotify URIs, malformed IDs and embedded encoded URLs alone', () => {
  const { Image, stats } = setup(); const img = new Image();
  for (const value of ['spotify:track:' + artworkId, 'spotify:image:abc',
    nativeImage + 'a', 'https://example.test/?image=' + nativeImage,
    'https%3A%2F%2Fi.scdn.co%2Fimage%2F' + artworkId]) {
    img.src = value; assert.equal(img.src, value);
  }
  assert.equal(stats.nativeReplaced, 0);
});
test('internal image URI can use the alternate CDN fallback', () => {
  const { Image, events, stats } = setup(); const img = new Image();
  img.src = nativeImage;
  events.error({target:img});
  assert.equal(img.src, 'https://image-cdn-fa.spotifycdn.com/image/' + artworkId);
  assert.equal(stats.fallback,1);
  events.load({target:img});
  assert.equal(stats.loaded,1);
});
