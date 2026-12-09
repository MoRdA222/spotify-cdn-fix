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
