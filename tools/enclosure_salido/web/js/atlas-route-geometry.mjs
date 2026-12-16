const DEG = Math.PI / 180;

function toUnit([lat, lng]) {
  const phi = lat * DEG;
  const lambda = lng * DEG;
  return [Math.cos(phi) * Math.cos(lambda), Math.cos(phi) * Math.sin(lambda), Math.sin(phi)];
}

function fromUnit([x, y, z]) {
  return [Math.atan2(z, Math.hypot(x, y)) / DEG, Math.atan2(y, x) / DEG];
}

function slerp(a, b, t) {
  if (t <= 0) return [...a];
  if (t >= 1) return [...b];
  const u = toUnit(a), v = toUnit(b);
  const dot = Math.max(-1, Math.min(1, u[0] * v[0] + u[1] * v[1] + u[2] * v[2]));
  const omega = Math.acos(dot);
  if (omega < 1e-7) return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  const sinOmega = Math.sin(omega);
  if (Math.abs(sinOmega) < 1e-7) return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  const left = Math.sin((1 - t) * omega) / sinOmega;
  const right = Math.sin(t * omega) / sinOmega;
  return fromUnit([u[0] * left + v[0] * right, u[1] * left + v[1] * right, u[2] * left + v[2] * right]);
}

export function interpolateGeodesic(waypoints, stepsPerSegment = 20) {
  if (!Array.isArray(waypoints) || waypoints.length < 2) return [];
  const points = [];
  for (let segment = 0; segment < waypoints.length - 1; segment += 1) {
    const start = waypoints[segment], end = waypoints[segment + 1];
    for (let step = 0; step < stepsPerSegment; step += 1) points.push(slerp(start, end, step / stepsPerSegment));
  }
  points.push([...waypoints.at(-1)]);
  return points;
}

function stableHash(value) {
  let hash = 2166136261;
  for (const char of String(value)) hash = Math.imul(hash ^ char.charCodeAt(0), 16777619);
  return hash >>> 0;
}

function cumulativeLengths(points) {
  const cumulative = [0];
  for (let i = 1; i < points.length; i += 1) {
    cumulative.push(cumulative[i - 1] + Math.hypot(points[i].x - points[i - 1].x, points[i].y - points[i - 1].y));
  }
  return cumulative;
}

function pointAtLength(points, lengths, target) {
  for (let index = 1; index < lengths.length; index += 1) {
    if (lengths[index] < target) continue;
    const span = lengths[index] - lengths[index - 1];
    const t = span ? (target - lengths[index - 1]) / span : 0;
    return {
      point: {
        x: points[index - 1].x + (points[index].x - points[index - 1].x) * t,
        y: points[index - 1].y + (points[index].y - points[index - 1].y) * t,
      },
      index,
    };
  }
  return { point: points.at(-1), index: points.length - 1 };
}

function roundWaypointCorners(points, sourceWaypoints, stepsPerSegment, radiusLimit, curveSteps = 6) {
  if (sourceWaypoints.length < 3) return points;
  const lengths = cumulativeLengths(points);
  const waypointCorners = [];

  for (let segment = 1; segment < sourceWaypoints.length - 1; segment += 1) {
    const waypointIndex = segment * stepsPerSegment;
    const previousLength = lengths[waypointIndex] - lengths[Math.max(0, waypointIndex - stepsPerSegment)];
    const nextLength = lengths[Math.min(lengths.length - 1, waypointIndex + stepsPerSegment)] - lengths[waypointIndex];
    const radius = Math.min(radiusLimit, previousLength * 0.18, nextLength * 0.18);
    if (radius < 1) continue;

    const entry = pointAtLength(points, lengths, lengths[waypointIndex] - radius);
    const exit = pointAtLength(points, lengths, lengths[waypointIndex] + radius);
    waypointCorners.push({
      startLength: lengths[waypointIndex] - radius,
      endLength: lengths[waypointIndex] + radius,
      control: points[waypointIndex],
      entry: entry.point,
      exit: exit.point,
    });
  }

  if (!waypointCorners.length) return points;
  const rounded = [];
  let cursor = 0;
  const push = point => {
    const previous = rounded.at(-1);
    if (!previous || Math.hypot(point.x - previous.x, point.y - previous.y) > 1e-5) rounded.push(point);
  };

  waypointCorners.forEach(corner => {
    while (cursor < points.length && lengths[cursor] < corner.startLength) push(points[cursor++]);
    push(corner.entry);
    for (let step = 1; step <= curveSteps; step += 1) {
      const t = step / curveSteps;
      const inverse = 1 - t;
      push({
        x: inverse * inverse * corner.entry.x + 2 * inverse * t * corner.control.x + t * t * corner.exit.x,
        y: inverse * inverse * corner.entry.y + 2 * inverse * t * corner.control.y + t * t * corner.exit.y,
      });
    }
    while (cursor < points.length && lengths[cursor] <= corner.endLength) cursor += 1;
  });

  while (cursor < points.length) push(points[cursor++]);
  return rounded;
}

export function buildDisplayPath(map, sourceWaypoints, routeId, parallelIndex = 0, parallelCount = 1, options = {}) {
  const zoom = options.zoom ?? map.getZoom();
  const stepsPerSegment = options.stepsPerSegment ?? 18;
  const sourceSamples = interpolateGeodesic(sourceWaypoints, stepsPerSegment);
  if (sourceSamples.length < 2) return { latLngs: sourceSamples, projected: [], arrow: null, sourceWaypoints };
  const projected = sourceSamples.map(([lat, lng]) => map.project([lat, lng], zoom));
  const lengths = cumulativeLengths(projected);
  const totalLength = lengths.at(-1) || 1;
  const first = projected[0];
  const last = projected.at(-1);
  const chordX = last.x - first.x;
  const chordY = last.y - first.y;
  const chordLength = Math.hypot(chordX, chordY);
  // Same-location records have no drawable corridor. Returning no arrow keeps
  // a zero-length record from becoming a floating marker or circular artifact.
  if (chordLength < 1) {
    const latLngs = sourceSamples.map(point => [...point]);
    return { latLngs, projected: projected.map(point => [point.x, point.y]), arrow: null, sourceWaypoints, routeId: String(routeId), parallelIndex, parallelCount };
  }
  const endpointKey = point => `${Number(point[0]).toFixed(6)},${Number(point[1]).toFixed(6)}`;
  const firstEndpoint = endpointKey(sourceWaypoints[0]);
  const lastEndpoint = endpointKey(sourceWaypoints.at(-1));
  const orientation = firstEndpoint <= lastEndpoint ? 1 : -1;
  const corridorId = [firstEndpoint, lastEndpoint].sort().join("|");
  const sign = (stableHash(corridorId) & 1) === 0 ? 1 : -1;
  const centeredIndex = parallelIndex - (parallelCount - 1) / 2;
  // Bound the whole corridor fan. The previous per-record spacing accumulated
  // without a ceiling and could send repeated voyages hundreds of pixels aside.
  const halfSpread = Math.min(options.maxParallelSpreadPx ?? 18, chordLength * 0.035);
  const laneSpacing = parallelCount > 1 ? (halfSpread * 2) / (parallelCount - 1) : 0;
  const laneOffset = centeredIndex * laneSpacing * orientation;
  // Only direct, approximate paths receive a very shallow arc. Source-backed
  // sea waypoints remain the route shape instead of being bent into loops.
  const curvature = sourceWaypoints.length > 2
    ? 0
    : Math.min(options.maxCurvePx ?? 12, chordLength * (options.curvature ?? 0.025));
  const corridorCurve = sign * curvature * orientation;
  const chordNormal = { x: -chordY / chordLength, y: chordX / chordLength };
  const curved = projected.map((point, index) => {
    const t = lengths[index] / totalLength;
    let normal = chordNormal;
    let offset = Math.sin(Math.PI * t) * corridorCurve;

    if (sourceWaypoints.length > 2) {
      const segmentCount = sourceWaypoints.length - 1;
      const segment = Math.min(segmentCount - 1, Math.floor(index / stepsPerSegment));
      const localIndex = index - segment * stepsPerSegment;
      const localT = Math.max(0, Math.min(1, localIndex / stepsPerSegment));
      const segmentStart = projected[segment * stepsPerSegment];
      const segmentEnd = projected[(segment + 1) * stepsPerSegment];
      const segmentX = segmentEnd.x - segmentStart.x;
      const segmentY = segmentEnd.y - segmentStart.y;
      const segmentLength = Math.hypot(segmentX, segmentY);
      if (segmentLength > 0) {
        normal = { x: -segmentY / segmentLength, y: segmentX / segmentLength };
        const boundedLaneOffset = Math.sign(laneOffset) * Math.min(Math.abs(laneOffset), segmentLength * 0.035);
        // Zero at each authored waypoint: lanes remain smooth, bounded, and
        // anchored to the supplied route geometry at every segment junction.
        offset = Math.sin(Math.PI * localT) * boundedLaneOffset;
      }
    } else {
      offset += Math.sin(Math.PI * t) * laneOffset;
    }

    return { x: point.x + normal.x * offset, y: point.y + normal.y * offset };
  });
  const displayPoints = roundWaypointCorners(curved, sourceWaypoints, stepsPerSegment, options.cornerRadiusPx ?? 10, options.cornerSamples ?? 6);
  const arrowT = options.arrowT ?? 0.62;
  const arrowIndex = Math.max(1, Math.min(displayPoints.length - 2, Math.round(arrowT * (displayPoints.length - 1))));
  const before = displayPoints[arrowIndex - 1], after = displayPoints[arrowIndex + 1];
  const angle = Math.atan2(after.y - before.y, after.x - before.x) / DEG;
  const latLngs = displayPoints.map(point => {
    const latLng = map.unproject(point, zoom);
    return [latLng.lat, latLng.lng];
  });
  return {
    latLngs,
    projected: displayPoints.map(point => [point.x, point.y]),
    arrow: { latLng: latLngs[arrowIndex], angle, t: arrowT },
    sourceWaypoints,
    routeId: String(routeId),
    parallelIndex,
    parallelCount,
  };
}

export function corridorKey(origin, destination) {
  return [String(origin), String(destination)].sort((a, b) => a.localeCompare(b, 'en')).join('↔');
}

export function routeOverlapRatio(projectedPaths, tolerancePx = 4) {
  let total = 0;
  let indistinguishable = 0;
  projectedPaths.forEach((path, pathIndex) => {
    for (let i = 1; i < path.length; i += 1) {
      const a = path[i - 1], b = path[i];
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (!length) continue;
      total += length;
      const midpoint = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      const nearest = projectedPaths.reduce((best, other, otherIndex) => {
        if (otherIndex === pathIndex) return best;
        for (let j = 1; j < other.length; j += 1) {
          const c = other[j - 1], d = other[j];
          const vx = d[0] - c[0], vy = d[1] - c[1];
          const span = vx * vx + vy * vy || 1;
          const t = Math.max(0, Math.min(1, ((midpoint[0] - c[0]) * vx + (midpoint[1] - c[1]) * vy) / span));
          best = Math.min(best, Math.hypot(midpoint[0] - (c[0] + t * vx), midpoint[1] - (c[1] + t * vy)));
        }
        return best;
      }, Infinity);
      if (nearest < tolerancePx) indistinguishable += length;
    }
  });
  return total ? indistinguishable / total : 0;
}
