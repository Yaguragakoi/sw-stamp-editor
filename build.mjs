// src/ を 1 枚の HTML（sw-stamp-editor.html）にまとめる
import { build } from 'esbuild';
import fs from 'node:fs';
const r = await build({ entryPoints: ['src/app.js'], bundle: true, minify: true, format: 'iife', target: 'es2022', write: false, charset: 'ascii', logLevel: 'info' });
const js = r.outputFiles[0].text.replace(/<\/script/g, '<\\/script');
const html = fs.readFileSync('src/index.html', 'utf8');
fs.mkdirSync('dist', { recursive: true });
fs.writeFileSync('dist/sw-stamp-editor.html', html.replace('/*BUNDLE*/', () => '\n' + js));
fs.writeFileSync('dist/bundle.js', js);
console.log('dist/sw-stamp-editor.html', js.length);
