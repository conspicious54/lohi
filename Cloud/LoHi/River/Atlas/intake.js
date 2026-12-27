/* Offline input only. Never load, evaluate or attach the supplied HTML. */
function parseGameFile(filename, text) {
  'use strict';
  function check(ok, message = 'Malformed route data') {
    if (!ok) throw new Error(message);
  }
  check(typeof filename === 'string' && filename.length <= 1024, 'Invalid filename');
  const file = filename.split(/[\\/]/).pop();
  const isAtlas = file === 'PlatteAtlas.html';
  const size = (isAtlas ? 32 : 4) * 1024 * 1024;
  check(typeof text === 'string' && text.length <= size && new TextEncoder().encode(text).length <= size,
    isAtlas ? 'Atlas exceeds 32 MiB' : 'Route file exceeds 4 MiB');
  text = text.replace(/^\uFEFF/, '').trim();
  const out = [], ids = new Set();
  let count = 0;
  const bounded = n => typeof n === 'number' && Number.isFinite(n) && Math.abs(n) <= 4096;
  const routeId = s => typeof s === 'string' && /^[a-zA-Z0-9_][a-zA-Z0-9_ .-]{0,95}$/.test(s) &&
    !Object.prototype.hasOwnProperty.call(Object.prototype, s) && s !== 'prototype';
  const dict = o => o !== null && typeof o === 'object' && !Array.isArray(o);
  function parseJson(s) {
    try { return JSON.parse(s); } catch (_) { throw new Error('Invalid route JSON'); }
  }
  function world(u, v) {
    check(bounded(u) && bounded(v), 'Bad Commons coordinates');
    return [.402 + (u + v) * Math.SQRT1_2, 205.975 + (v - u) * Math.SQRT1_2];
  }
  function add(id, name, kind, points, verified = false) {
    check(routeId(id) && !ids.has(id), 'Invalid or duplicate route ID');
    check(typeof name === 'string' && name.trim() && name.length <= 240 &&
      !/[<>\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/.test(name), 'Invalid route name');
    check(Array.isArray(points) && points.length >= 2, 'Missing route points');
    count += points.length;
    check(out.length < 4096 && count <= 200000, 'Too many routes or points');
    const p = points.map(q => {
      check(Array.isArray(q) && q.length === 2 && q.every(bounded), 'Expected finite district XY metres');
      return [q[0], q[1]];
    });
    check(p.some(q => q[0] !== p[0][0] || q[1] !== p[0][1]), 'Zero length route');
    ids.add(id);
    out.push({id, name, kind, p, verified: verified === true});
  }
  function lines() {
    const rows = text.split(/\r?\n/);
    check(rows.length <= 210000 && rows.every(s=>s.length <= 512000), 'Excessive line count or line length');
    return rows.map(s=>s.trim()).filter(Boolean);
  }
  function number(str) {
    check(typeof str === 'string' && str.length <= 32 &&
      /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?$/.test(str), 'Expected decimal number');
    const n = Number(str);
    check(Number.isFinite(n));
    return n;
  }
  function xyz(row) {
    check(row.length === 3 && row.every(bounded), 'Expected XYZ metres');
    return [row[0],row[1]];
  }
  if (isAtlas) {
    // Match the project's inert data island in either attribute order.
    const rx = /<script\s+(?:type=["']application\/json["']\s+id=["']data["']|id=["']data["']\s+type=["']application\/json["'])\s*>/ig;
    const marker = rx.exec(text);
    check(marker && !rx.exec(text), 'Expected one Platte atlas data block');
    const begin = marker.index + marker[0].length;
    const end = text.indexOf('<' + '/script>', begin);
    check(end > begin && end - begin <= 4 * 1024 * 1024, 'Missing or oversized route data block');
    const data = parseJson(text.slice(begin, end));
    check(dict(data) && Array.isArray(data.routes) && data.routes.length <= 4096, 'Missing atlas routes');
    for (const r of data.routes) {
      check(dict(r) && typeof r.kind === 'string');
      if (r.kind === 'review') continue;
      check(['new','park','walk','bike'].includes(r.kind), 'Unknown atlas route kind');
      add(r.id, r.name === undefined ? r.id : r.name, r.kind === 'new' ? 'walk' : r.kind, r.p, r.verified);
    }
  } else if (file === 'PlatteWalks.json') {
    const data = parseJson(text);
    check(dict(data));
    for (const [id, pts] of Object.entries(data)) {
      check(Array.isArray(pts) && pts.length <= 200000);
      add(id, id, 'walk', pts.map(q=>{
        check(Array.isArray(q) && q.length === 2 && q.every(bounded), 'Expected [U,D] metres');
        const [u,d] = q;
        return world(u, 333 - .257 * Math.max(-160,u) + d);
      }));
    }
  } else if (file === 'Commons.paths') {
    lines().forEach((s,i)=>{
      const points = s.replace(/;$/, '').split(';').map(tuple=>{
        const col = tuple.split(',').map(t=>t.trim());
        check(col.length === 3 && col.every(v=>/^[+-]?\d+$/.test(v)), 'Expected XYZ integer centimetres');
        return xyz(col.map(t=>number(t)/100));
      });
      add('Commons'+(i+1), 'Commons '+(i+1), 'park', points);
    });
  } else if (file === 'BikeLanes.inl') {
    const routes = new Map();
    for (const line of lines()) {
      if (line.startsWith('//')) continue;
      check(line.length <= 200 && line.startsWith('{') && line.endsWith('},'), 'Expected bicycle lane table');
      const cells = line.slice(1,-2).split(',').map(s=>s.trim());
      check(cells.length === 4 && /^(?:0|[1-9]\d{0,2})$/.test(cells[0]), 'Expected lane, U, V, H');
      const id = cells.shift();
      const [u,v] = xyz(cells.map(number));
      if (!routes.has(id)) routes.set(id,[]);
      routes.get(id).push(world(u,v));
    }
    for (const [id,pts] of routes) add('BikeLane'+id, 'Bike lane '+id, 'bike', pts);
  } else if (/^Platte(?:[a-zA-Z0-9]{1,48}Walk|FlowFinal|FlowCross)\.txt$/.test(file)) {
    let id = '', group = [];
    for (const line of lines()) {
      check(line.length <= 240);
      const [key,...rest] = line.split(/\s+/);
      check(routeId(key) && rest.length === 3, 'Expected route X Y Z in metres');
      if (id && key !== id) {
        add(id,id,'target',group);
        group = [];
      }
      id = key;
      group.push(xyz(rest.map(number)));
    }
    if (id) add(id,id,'target',group);
  } else {
    throw new Error('Unsupported game input. Choose a listed route file.');
  }
  check(out.length > 0, 'No game routes found');
  return out;
}
if (typeof module !== 'undefined' && module.exports) module.exports = {parseGameFile};
