#!/usr/bin/env node
// Rewrites root-absolute links ("/x") in a static copy's public/ HTML and CSS
// into document-relative links ("../x"), so the same files work both on the
// github.io project path (/FFC-EX-<domain>/) and on the custom domain after
// cutover. Also drops WordPress-only <link> tags (feeds, wp-json, xmlrpc,
// oEmbed, EditURI, wlwmanifest, pingback) that point at endpoints a static
// host cannot serve, and turns absolute links to the site's own domain into
// relative ones so navigation stays on the copy.
//
// Usage: node scripts/relativize-static-links.mjs <publicDir> <domain> [--check]
import { readdirSync, readFileSync, writeFileSync, statSync } from 'node:fs'
import { join, relative, dirname, sep } from 'node:path'

const [, , root = 'public', domain = '', flag] = process.argv
const check = flag === '--check'
// Next-generated or template-owned paths are built with basePath already.
const SKIP_DIRS = new Set(['_next', '_ffc-assets'])

function walk(dir, out = []) {
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, e.name)
    if (e.isDirectory()) {
      if (!SKIP_DIRS.has(e.name)) walk(p, out)
    } else if (/\.(html?|css)$/i.test(e.name)) out.push(p)
  }
  return out
}

const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
const ownOrigin = domain
  ? new RegExp(`https?:(?:\\\\?/){2}(?:www\\.)?${esc(domain)}(?=[/"'\\s)?#]|$)`, 'gi')
  : null

function prefixFor(file) {
  const depth = relative(root, dirname(file)).split(sep).filter(Boolean).length
  return depth ? '../'.repeat(depth) : './'
}

// "../x" that climbs above the site root (httrack writes the home page's
// sibling-host folders as "../fonts.googleapis.com/x") resolves to the domain
// root on a custom domain but escapes /FFC-EX-<domain>/ on github.io. Clamp it
// to the site root, which is what the custom domain did anyway.
function clamp(url, prefix) {
  const depth = prefix === './' ? 0 : prefix.length / 3
  let ups = 0
  let rest = url
  while (rest.startsWith('../')) {
    ups++
    rest = rest.slice(3)
  }
  return ups <= depth ? url : prefix + rest
}

// "/x" -> prefix + "x". Leaves "//cdn", "/" handled as prefix (index).
function rel(url, prefix) {
  if (url.startsWith('../')) return clamp(url, prefix)
  if (!url.startsWith('/') || url.startsWith('//')) return url
  const rest = url.slice(1)
  return rest === '' ? prefix : prefix + rest
}

const WP_LINK =
  /<link\b[^>]*\brel=["'](?:alternate|EditURI|wlwmanifest|pingback|https:\/\/api\.w\.org\/|shortlink)["'][^>]*>\s*/gi
const WP_HREF = /href=["'][^"']*(?:\/feed\/|wp-json|xmlrpc\.php|oembed)[^"']*["']/i

let changedFiles = 0
let changedRefs = 0
for (const file of walk(root)) {
  const before = readFileSync(file, 'utf8')
  const prefix = prefixFor(file)
  let s = before
  if (ownOrigin) s = s.replace(ownOrigin, '')
  if (/\.html?$/i.test(file)) {
    // Resource hints at httrack's local host folders ("./fonts.googleapis.com/")
    // point at a directory, not a host: they only produce 404s.
    s = s.replace(/<link\b[^>]*\brel=["'](?:dns-prefetch|preconnect)["'][^>]*>\s*/gi, (m) =>
      /href=["'](?:https?:)?\/\//i.test(m) ? m : ''
    )
    s = s.replace(WP_LINK, (m) =>
      WP_HREF.test(m) || /EditURI|wlwmanifest|pingback|api\.w\.org|shortlink/i.test(m) ? '' : m
    )
    // Anchors to WordPress-only endpoints (login, RSS feeds) and to httrack's
    // bot-trap pages ("Secret Link" -> <16 hex>/index.html) lead nowhere on a
    // static host: keep the text, drop the link (drop the trap link entirely).
    s = s.replace(
      /<a\b[^>]*\bhref=["'][^"']*(?:wp-login\.(?:php|html)|(?:^|\/|\.)feed\/|[0-9a-f]{16}\/index\.html)[^"']*["'][^>]*>([\s\S]*?)<\/a>/gi,
      (m, text) => {
        changedRefs++
        return /secret link/i.test(text) ? '' : text
      }
    )
    s = s.replace(
      /\b(href|src|action|poster|data-src|data-bg|data-href|content)=(["'])((?:\/|\.\.\/)[^"']*)\2/gi,
      (m, a, q, u) => {
        if (a.toLowerCase() === 'content' && !/\.(png|jpe?g|webp|gif|svg|ico)(\?|$)/i.test(u))
          return m
        const r = rel(u, prefix)
        if (r !== u) changedRefs++
        return `${a}=${q}${r}${q}`
      }
    )
    s = s.replace(/\b(srcset|data-srcset)=(["'])([^"']*)\2/gi, (m, a, q, v) => {
      const out = v
        .split(',')
        .map((part) => {
          const t = part.trim()
          const [u, ...d] = t.split(/\s+/)
          const r = rel(u, prefix)
          if (r !== u) changedRefs++
          return [r, ...d].join(' ')
        })
        .join(', ')
      return `${a}=${q}${out}${q}`
    })
  }
  s = s.replace(/url\(\s*(["']?)((?:\/|\.\.\/)[^)"']*)\1\s*\)/gi, (m, q, u) => {
    const r = rel(u, prefix)
    if (r !== u) changedRefs++
    return `url(${q}${r}${q})`
  })
  if (s !== before) {
    changedFiles++
    if (!check) writeFileSync(file, s)
  }
}
console.log(
  `${check ? '[check] ' : ''}${changedFiles} files, ${changedRefs} root-absolute refs made relative`
)
if (check && changedFiles) process.exit(1)
