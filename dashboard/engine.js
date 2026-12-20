const $ = id => document.getElementById(id),
  limits = {
    'PM2.5': 60,
    PM10: 100,
    NO2: 80,
    SO2: 80,
    NH3: 400
  },
  pollutants = Object.keys(limits),
  seasons = ['Winter', 'Pre-monsoon', 'Monsoon', 'Post-monsoon'],
  bands = ['Good', 'Satisfactory', 'Moderate', 'Poor', 'Very Poor', 'Severe', 'Missing'];
const colors = {
  blue: '#007573',
  orange: '#bd541f',
  gray: '#72858b'
};
let view = 0,
  selectedDate = null,
  selected = [];
const valid = x => x !== null && Number.isFinite(x),
  vals = (r, i) => r.map(x => x[i]).filter(valid),
  avg = x => x.length ? x.reduce((a, b) => a + b, 0) / x.length : null,
  rate = x => x.length ? 100 * avg(x) : null,
  pct = x => x === null ? '—' : x.toFixed(1) + '%',
  fmt = x => x === null ? '—' : x.toLocaleString('en-US'),
  median = x => {
    let a = x.slice().sort((a, b) => a - b);
    return a.length ? (a[(a.length - 1) >> 1] + a[a.length >> 1]) / 2 : null
  },
  group = (r, fn) => {
    let m = new Map;
    for (const x of r) {
      let k = fn(x);
      if (!m.has(k)) m.set(k, []);
      m.get(k).push(x)
    }
    return m
  };

function options(id, vs, all = true) {
  $(id).replaceChildren(...(all ? ['All', ...vs] : vs).map(v => new Option(v, v)))
}
options('state', [...new Set(META.map(x => x[1]))].sort());
options('season', seasons);
options('poll', pollutants, false);

function cities() {
  let old = $('city').value;
  options('city', META.filter(x => $('state').value === 'All' || x[1] === $('state').value).map(x => x[0]));
  if ([...$('city').options].some(x => x.value === old)) $('city').value = old
}
cities();
const cityMeta = new Map(META.map(x => [x[0], x]));
const config = {
  responsive: false,
  displaylogo: false,
  displayModeBar: false,
  scrollZoom: false,
  modeBarButtonsToRemove: ['lasso2d', 'select2d']
};
const base = {
  paper_bgcolor: 'white',
  plot_bgcolor: 'white',
  font: {
    family: 'Segoe UI, Arial',
    size: 13,
    color: '#18313c'
  },
  margin: {
    l: 58,
    r: 20,
    t: 18,
    b: 55
  },
  xaxis: {
    gridcolor: '#e3eae9',
    automargin: true
  },
  yaxis: {
    gridcolor: '#e3eae9',
    automargin: true
  },
  hoverlabel: {
    bgcolor: '#15343d',
    font: {
      color: 'white'
    }
  },
  showlegend: false
};

function plot(id, traces, layout = {}, click = null) {
  const el = $(id);
  let l = {
    ...base,
    ...layout
  };
  for (const k of ['xaxis', 'yaxis']) {
    l[k] = {
      ...base[k],
      ...l[k]
    };
    l[k].fixedrange = true;
    if (typeof l[k].title === 'string') l[k].title = {
      text: l[k].title
    }
  };
  for (const t of traces) {
    if (t.colorbar && typeof t.colorbar.title === 'string') t.colorbar.title = {
      text: t.colorbar.title
    };
    if (t.marker?.colorbar && typeof t.marker.colorbar.title === 'string') t.marker.colorbar.title = {
      text: t.marker.colorbar.title
    }
  };
  if (!traces.length) {
    l.xaxis.visible = false;
    l.yaxis.visible = false
  }
  if (!traces.length) l.annotations = [{
    text: 'No observations in this selection',
    xref: 'paper',
    yref: 'paper',
    x: .5,
    y: .5,
    showarrow: false
  }];
  l.width = el.clientWidth;
  l.height = el.clientHeight;
  Plotly.react(el, traces, l, config).then(() => {
    el.removeAllListeners('plotly_click');
    if (click) el.on('plotly_click', e => click(e.points[0]))
  })
}

function choose(c) {
  if (!cityMeta.has(c)) return;
  if ($('state').value !== 'All' && $('state').value !== cityMeta.get(c)[1]) $('state').value = 'All';
  cities();
  $('city').value = c;
  selectedDate = null;
  render()
}

function filter(r) {
  let c = $('city').value,
    s = $('state').value,
    f = $('start').value,
    t = $('end').value,
    se = $('season').value;
  return r.filter(x => (c === 'All' || x[0] === c) && (s === 'All' || cityMeta.get(x[0])?.[1] === s) && (!f || x[
    1] >= f) && (!t || x[1] <= t) && (se === 'All' || x[2] === se))
}

function table(id, headers, rows) {
  let el = $(id),
    t = document.createElement('table'),
    thead = t.createTHead(),
    tr = thead.insertRow();
  for (const h of headers) {
    let th = document.createElement('th');
    th.textContent = h;
    tr.append(th)
  }
  let body = t.createTBody();
  for (let row of rows) {
    let tr = body.insertRow();
    for (let val of row) {
      let cell = tr.insertCell();
      if (val instanceof Node) cell.append(val);
      else cell.textContent = val ?? '—'
    }
  }
  el.replaceChildren(t)
}
// Compact row arrays follow COLUMNS from build_offline.py. City and station records stay separate.
const ratio = (n, d) => d ? 100 * n / d : null;

function barList(id, rows, click, headers = ['City', 'Poor+ share', 'Rate', 'Days'], highlight = true) {
  let el = $(id);
  el.replaceChildren();
  if (!rows.length) {
    el.textContent = 'No eligible observations. Widen the date range or clear the filters.';
    return
  }
  let h = document.createElement('div');
  h.className = 'rhead';
  h.innerHTML = headers.map(t => '<span>' + t + '</span>').join('');
  el.append(h);
  rows.forEach(([name, r, n, tip], i) => {
    let row = document.createElement(click ? 'button' : 'div');
    row.className = 'rbar' + (i === 0 && highlight ? ' hot' : '');
    row.title = tip || name;
    row.innerHTML = '<span></span><span class="track"><i style="width:' + (r || 0) + '%"></i></span><b>' + pct(
      r) + '</b><em>' + fmt(n) + '</em>';
    row.firstChild.textContent = name;
    if (click) row.onclick = () => click(name);
    el.append(row)
  })
}

function monthly(rows, col) {
  let groups = group(rows, x => x[1].slice(0, 7)),
    keys = [...groups.keys()].sort(),
    months = [];
  if (keys.length) {
    let d = new Date(keys[0] + '-01T00:00:00Z');
    while (d.toISOString().slice(0, 7) <= keys.at(-1)) {
      let k = d.toISOString().slice(0, 7),
        a = vals(groups.get(k) || [], col);
      months.push([k, rate(a), a.length]);
      d.setUTCMonth(d.getUTCMonth() + 1)
    }
  }
  return months
}

function timeplot(id, months) {
  plot(id, months.some(x => x[2]) ? [{
    type: 'scatter',
    mode: 'lines+markers',
    x: months.map(x => x[0] + '-01'),
    y: months.map(x => x[1]),
    customdata: months.map(x => x[2]),
    line: {
      color: colors.blue,
      width: 2.6
    },
    marker: {
      size: 5
    },
    fill: 'none',
    connectgaps: false,
    hovertemplate: '%{x|%b %Y} · %{y:.1f}%<br>%{customdata} reports<extra></extra>'
  }] : [], {
    margin: {
      l: 43,
      r: 20,
      t: 12,
      b: 38
    },
    xaxis: {
      type: 'date',
      nticks: innerWidth < 640 ? 4 : 7
    },
    yaxis: {
      range: [0, 100],
      ticksuffix: '%',
      dtick: 20
    }
  })
}

function render() {
  if (view === 3) {
    lab();
    return
  }
  const r = selected = filter(DATA),
    p = $('poll').value,
    pi = pollutants.indexOf(p),
    bi = 9 + pi,
    obs = vals(r, 4),
    poor = rate(vals(r, 5)),
    pv = vals(r, bi),
    coverage = ratio(obs.length, r.length);
  const cg = [...group(r, x => x[0])].map(([c, a]) => ({
    c,
    n: vals(a, 5).length,
    r: rate(vals(a, 5)),
    m: cityMeta.get(c),
    cov: ratio(vals(a, 5).length, a.length),
    high: a.filter(x => x[4] > 500).length
  }));
  let screened = view === 0 && $('coverage').checked;
  let ranked = cg.filter(x => x.n >= 30 && (!screened || x.cov >= 90)).sort((a, b) => b.r - a.r),
    top = ranked[0];
  let cards = [
    ['Reported AQI days', fmt(obs.length), 'of ' + fmt(r.length) + ' city-days'],
    ['Poor+ share', pct(poor), 'Poor or worse · AQI > 200 · ' + fmt(r.filter(x => x[5] === 1).length) + ' days'],
    ['Median AQI', fmt(median(vals(r, 6))), '0–500 only · reference 100'],
    [p + ' breaches', pct(rate(pv)), fmt(pv.filter(v=>v===1).length)+' of '+fmt(pv.length)+' above '+limits[p]+' µg/m³'],
    ['AQI completeness', pct(coverage), '90% project benchmark']
  ];
  $('cards').innerHTML = cards.map(x => '<article class="kpi"><span>' + x[0] + '</span><b>' + x[1] +
    '</b><small>' + x[2] + '</small></article>').join('');
  let summary = $('summary');
  summary.className = (!r.length || coverage < 90 && coverage !== null && cg.length === 1) ? 'warn' : '';
  summary.textContent = !r.length ? ($('start').value > $('end').value && $('end').value ?
      'Start date is after end date. Change the date range or reset.' :
      'No city-days match. Widen the dates or reset.') : !top ?
    'No city meets the ranking criteria. The cards still show the entire selection.' : (ranked.length === 1 ? top
      .c + ' recorded ' : top.c + ' leads with ') + pct(top.r) + ' Poor+ across ' + fmt(top.n) + ' reports (' +
    pct(top.cov) + ' complete). ' + (top.high ? 'Check ' + fmt(top.high) + ' readings above 500 before acting. ' :
      '') + (screened ? 'The 90% rule applies only to the ranking.' : view === 0 ?
      'Choose Evidence lab to test the result.' : fmt(r.filter(x => x[7]).length) +
      ' city-days flagged for review.');
  $('export').disabled = !r.length;
  if (view === 0) {
    barList('rank', ranked.slice(0, 10).map(x => [x.c, x.r, x.n, x.c + ' · ' + pct(x.cov) + ' complete · ' + x
      .high + ' above 500'
    ]), choose);
    let m = monthly(r, 5);
    timeplot('trend', m);
    let peak = m.filter(x => x[2]).sort((a, b) => b[1] - a[1])[0];
    $('peak').textContent = peak ? 'Highest monthly share in selection · ' + peak[0] + ' · ' + pct(peak[1]) +
      ' of ' + fmt(peak[2]) + ' reports. City coverage changes over time.' : 'No reported AQI.';
    let g = group(r, x => x[2]);
    barList('seasonchart', seasons.map(s => [s, rate(vals(g.get(s) || [], 5)), vals(g.get(s) || [], 5).length]),
      s => {
        $('season').value = s;
        render()
      }, ['Season', 'Poor+ share', 'Rate', 'Days'], false);
    let names = [...bands.slice(0, 6), 'Over 500', 'Missing'],
      counts = names.map(b => r.filter(x => x[4] > 500 ? b === 'Over 500' : x[3] === b).length);
    plot('bands', r.length ? [{
      type: 'bar',
      x: names,
      y: counts,
      text: counts.map(fmt),
      textposition: 'outside',
      cliponaxis: false,
      marker: {
        color: names.map((_, i) => i === 7 ? colors.gray : i > 2 ? colors.orange : colors.blue)
      },
      hovertemplate: '%{x} · %{y:,} days<extra></extra>'
    }] : [], {
      margin: {
        l: 48,
        r: 20,
        t: 25,
        b: 65
      },
      yaxis: {
        rangemode: 'tozero'
      },
      xaxis: {
        tickangle: -35
      }
    });
  } else if (view === 1) analysis(r, p, pi, bi);
  else geo(cg)
}

function analysis(r, p, pi, bi) {
  let b = pollutants.map((k, i) => rate(vals(r, 9 + i)));
  plot('breach', b.some(valid) ? [{
    type: 'bar',
    x: pollutants,
    y: b,
    customdata: pollutants.map((k, i) => vals(r, 9 + i).length),
    marker: {
      color: pollutants.map(k => k === p ? colors.orange : colors.blue)
    },
    text: b.map(pct),
    textposition: 'outside',
    cliponaxis: false,
    hovertemplate: '%{x} · %{y:.1f}%<br>%{customdata:,} readings<extra></extra>'
  }] : [], {
    margin: {
      l: 46,
      r: 10,
      t: 24,
      b: 32
    },
    yaxis: {
      range: [0, 100],
      ticksuffix: '%'
    }
  }, e => {
    $('poll').value = e.x;
    render()
  });
  let poor = r.filter(x => x[5] === 1),
    poorVals = vals(poor, bi);
  $('breachnote').textContent = p + ' exceeded ' + limits[p] + ' µg/m³ on ' + fmt(poorVals.filter(v => v === 1)
    .length) + ' of ' + fmt(poorVals.length) + ' measured Poor+ days (' + pct(rate(poorVals)) + ').';
  let paired = poor.filter(x => valid(x[9]) && valid(x[10]));
  barList('pairs', ['Both', 'PM10 only', 'PM2.5 only', 'Neither'].map((name, i) => {
    let n = paired.filter(x => 2 * x[9] + x[10] === [3, 1, 2, 0][i]).length;
    return [name, ratio(n, paired.length), n]
  }), null, ['Breaches', 'Share', 'Rate', 'Days'], false);
  let note = document.createElement('div');
  note.className = 'note';
  note.textContent = fmt(paired.length) + ' of ' + fmt(poor.length) +
    ' Poor+ days have both readings. Co-occurrence cannot identify the source of emissions.';
  $('pairs').append(note);
  $('heatTitle').textContent = p + ' breaches by city and season';
  let grid = group(r, x => x[0] + '|' + x[2]),
    names = [...new Set(r.map(x => x[0]))].sort();
  table('heat', ['City', 'Winter', 'Pre-monsoon', 'Monsoon', 'Post-monsoon'], names.map(c => [c, ...seasons.map(
    s => {
      let a = vals(grid.get(c + '|' + s) || [], bi),
        v = rate(a);
      if (v === null) return '—';
      let btn = document.createElement('button');
      btn.textContent = pct(v);
      btn.title = c + ' · ' + s + ' · ' + pct(v) + ' of ' + fmt(a.length) + ' readings';
      btn.setAttribute('aria-label', btn.title);
      btn.style.background = 'rgb(' + [232 - 2.25 * v, 245 - 1.62 * v, 243 - 1.56 * v].map(Math.round)
        .join(',') + ')';
      const lum = [232 - 2.25 * v, 245 - 1.62 * v, 243 - 1.56 * v].reduce((a, x, i) => a + [.2126, .7152,
        .0722
      ][i] * Math.pow((Math.round(x) / 255 + .055) / 1.055, 2.4), 0);
      btn.style.color = lum < .179 ? 'white' : 'black';
      btn.onclick = () => {
        $('season').value = s;
        choose(c)
      };
      return btn
    })]));
  let v = vals(r, 14 + pi);
  $('distnote').textContent = 'Dashed line at ' + limits[p] + ' µg/m³. The histogram uses all ' + fmt(v.length) +
    ' measurements.';
  plot('dist', v.length ? [{
    type: 'histogram',
    x: v,
    nbinsx: 45,
    marker: {
      color: colors.blue
    }
  }] : [], {
    xaxis: {
      title: p + ' (µg/m³)'
    },
    yaxis: {
      title: 'City-days'
    },
    shapes: v.length ? [{
      type: 'line',
      x0: limits[p],
      x1: limits[p],
      y0: 0,
      y1: 1,
      yref: 'paper',
      line: {
        color: colors.orange,
        dash: 'dash',
        width: 3
      }
    }] : []
  });
  let q = r.filter(x => valid(x[14 + pi]) && valid(x[6])),
    stride = Math.max(1, Math.ceil(q.length / 4000)),
    sample = q.filter((x, i) => i % stride === 0);
  $('scatter-description').textContent = 'Showing ' + fmt(sample.length) + ' of ' + fmt(q.length) +
    ' pairs. Display stride = ' + stride + '. AQI depends on pollutant levels.';
  plot('scatter', sample.length ? [{
    type: 'scatter',
    mode: 'markers',
    x: sample.map(x => x[14 + pi]),
    y: sample.map(x => x[6]),
    text: sample.map(x => x[0] + ' ' + x[1]),
    marker: {
      color: colors.blue,
      opacity: .42,
      size: 5
    }
  }] : [], {
    xaxis: {
      title: p + ' (µg/m³)'
    },
    yaxis: {
      title: 'AQI (0–500)',
      range: [0, 500]
    }
  });
  let flags = r.filter(x => x[7]);
  options('flagdate', [...new Set(flags.map(x => x[1]))].sort());
  if (selectedDate) $('flagdate').value = selectedDate;

  function review(date) {
    selectedDate = date && date !== 'All' ? date : null;
    $('flagdate').value = selectedDate || 'All';
    let f = flags.filter(x => !selectedDate || x[1] === selectedDate).sort((a, b) => b[4] - a[4]);
    table('review', ['City', 'Date', 'AQI', 'Reason', 'NO (µg/m³)', 'CO (mg/m³)', 'Stations reporting'], f.map(
      x => [x[0], x[1], x[4], x[4] > 500 ? 'Outside 0–500' : 'Robust score ' + x[21].toFixed(2), x[19], x[20],
        x[8]
      ]));
    $('flagExport').disabled = !f.length;
    $('flagExport').textContent = 'Review CSV · ' + fmt(f.length) + ' rows';
    $('flagExport').onclick = () => downloadRows(f, 'flagged_city_days' + (selectedDate ? '_' + selectedDate : '') + '.csv');
    $('review').scrollTop = 0
  }
  $('flagdate').onchange = e => review(e.target.value);
  review(selectedDate);
  plot('anomaly', flags.length ? [{
    type: 'scatter',
    mode: 'markers',
    x: flags.map(x => x[1]),
    y: flags.map(x => x[4]),
    text: flags.map(x => x[0]),
    customdata: flags.map(x => x[1]),
    marker: {
      color: flags.map(x => x[4] > 500 ? colors.orange : colors.blue),
      symbol: flags.map(x => x[4] > 500 ? 'circle' : 'diamond'),
      size: 8
    },
    hovertemplate: '%{text} %{x} · %{y}<extra></extra>'
  }] : [], {
    yaxis: {
      title: 'Reported AQI'
    },
    xaxis: {
      type: 'date'
    }
  }, e => review(e.customdata));
}

function geo(cg) {
  let m = cg.filter(x => x.n > 0),
    lines = OUTLINE.map(a => ({
      type: 'scatter',
      mode: 'lines',
      x: a.map(q => q[0]),
      y: a.map(q => q[1]),
      line: {
        color: '#90a8b0',
        width: 1
      },
      fill: 'toself',
      fillcolor: '#ecf2f3',
      hoverinfo: 'skip'
    }));

  function points(a, pop = false) {
    return {
      type: 'scatter',
      mode: 'markers+text',
      x: a.map(x => pop ? x.m[4] / 1e6 : x.m[3]),
      y: a.map(x => pop ? x.r : x.m[2]),
      text: a.map(x => a.length === 1 || ['Delhi', 'Patna', 'Ahmedabad', 'Mumbai'].includes(x.c) ? x.c : ''),
      textposition: a.map(x => x.c === 'Delhi' && !pop ? 'top right' : x.c === 'Mumbai' ? 'top left' : x.c ===
        'Ahmedabad' && !pop ? 'middle left' : 'top center'),
      textfont: {
        size: 12
      },
      customdata: a.map(x => x.c),
      hovertext: a.map(x => x.c + ' · ' + pct(x.r) + ' Poor+<br>' + fmt(x.n) + ' reports' + (pop ? '<br>' + fmt(x
        .m[4]) + ' residents' : '')),
      hovertemplate: '%{hovertext}<extra></extra>',
      marker: {
        size: a.map(x => Math.max(9, Math.sqrt(x.n) * .58)),
        color: pop ? colors.blue : a.map(x => x.r),
        cmin: 0,
        cmax: 100,
        colorscale: [
          [0, '#b1e2d7'],
          [.5, '#007b79'],
          [1, '#112541']
        ],
        showscale: !pop,
        colorbar: {
          title: '%',
          thickness: 10,
          len: .78
        },
        opacity: pop ? .78 : 1,
        line: {
          color: '#15343d',
          width: 1
        }
      }
    }
  }
  plot('map', m.length ? [...lines, points(m)] : [], {
    xaxis: {
      range: [65, 99],
      visible: false,
      constrain: 'domain'
    },
    yaxis: {
      range: [6, 38],
      scaleanchor: 'x',
      visible: false
    },
    margin: {
      l: 15,
      r: 20,
      t: 5,
      b: 5
    }
  }, e => {
    if (e.customdata) choose(e.customdata)
  });
  let pop = m.filter(x => valid(x.m[4]));
  plot('pop', pop.length ? [points(pop, true)] : [], {
    xaxis: {
      title: '2011 population (millions)',
      range: [0, 14]
    },
    yaxis: {
      title: 'Poor+ share (%)',
      range: [0, 100]
    }
  }, e => choose(e.customdata));
  $('popnote').textContent = pop.length + ' of ' + m.length +
    ' cities with reported AQI have population data in this selection.';
  const st = [...group(filter(ST), x => x[3])].map(([id, a]) => ({
    id,
    a,
    n: vals(a, 5).length,
    r: rate(vals(a, 5)),
    c: a[0][0]
  })).sort((a, b) => (b.r ?? -1) - (a.r ?? -1));
  $('stationTitle').textContent = 'Station detail · ' + ($('city').value === 'All' ? st.length + ' stations' : $(
    'city').value);
  $('stationpanel').hidden = true;

  function detail(id) {
    let station = st.find(x => x.id === id);
    $('stationpanel').hidden = false;
    $('localtitle').textContent = id + ' · ' + NAMES[id] + ' · monthly Poor+ share';
    timeplot('local', monthly(station.a, 5));
    $('stationpanel').scrollIntoView({
      block: 'nearest'
    })
  }
  let best = st.filter(x => x.n >= 30).slice(0, 10).reverse();
  plot('station', best.length ? [{
    type: 'bar',
    orientation: 'h',
    x: best.map(x => x.r),
    y: best.map(x => x.id),
    customdata: best.map(x => x.id),
    text: best.map(x => pct(x.r)),
    textposition: 'auto',
    marker: {
      color: colors.blue
    },
    hovertext: best.map(x => NAMES[x.id] + ' · ' + pct(x.r) + ' of ' + fmt(x.n)),
    hovertemplate: '%{hovertext}<extra></extra>'
  }] : [], {
    xaxis: {
      range: [0, 100],
      ticksuffix: '%'
    },
    margin: {
      l: 76,
      r: 26,
      t: 10,
      b: 35
    }
  }, e => detail(e.customdata));
  table('stationtable', ['Station', 'Location', 'City', 'AQI days', 'Poor+ share', 'Above 500'], st.map(x => {
    let b = document.createElement('button');
    b.textContent = x.id;
    b.onclick = () => detail(x.id);
    return [b, NAMES[x.id], x.c, fmt(x.n), pct(x.r), fmt(x.a.filter(y => y[4] > 500).length)]
  }));
  $('stationtable').scrollTop = 0;
}

function lab() {
  let rows = DATA.filter(x => valid(x[19]) && valid(x[20]));
  let audit = ['Ahmedabad', 'Other cities'].map((name, i) => {
    let a = rows.filter(x => i ? x[0] !== 'Ahmedabad' : x[0] === 'Ahmedabad'),
      n = a.filter(x => x[19] === x[20]).length;
    return [name, fmt(n), fmt(a.length), i ? (100 * n / a.length).toFixed(2) + '%' : pct(ratio(n, a.length))]
  });
  table('audit', ['Sample', 'Equal', 'Paired', 'Share'], audit);
  let idx = $('scenario').selectedIndex,
    d = DATA.filter(x => valid(x[4]) && (!(idx % 2) || valid(x[6])) && (idx < 2 || x[0] !== 'Ahmedabad')),
    sg = group(d, x => x[2]);
  let results = seasons.map(s => [s, rate(vals(sg.get(s), 5)), sg.get(s).length]);
  barList('compare', results, null, ['Season', 'Poor+ share', 'Rate', 'Days']);
  $('verdict').textContent = 'Overall · ' + pct(rate(vals(d, 5))) + ' of ' + fmt(d.length) +
    ' reports. Winter exceeds monsoon by ' + (results[0][1] - results[2][1]).toFixed(1) +
    ' percentage points. Prepare before winter while the source fields are checked.';
  let t = $('cutoff').value,
    tree = MODEL.thresholds[t],
    base = MODEL.baseline;
  table('modelmatrix', ['Rule', 'Hits', 'False flags', 'Missed', 'Precision', 'Recall', 'F1'], [base, tree].map((a,
    i) => [i ? 'Tree ' + t + '%' : 'Repeat', fmt(a.hits), fmt(a.false_alarms), fmt(a.misses), pct(100 * a
    .precision), pct(100 * a.recall), a.f1.toFixed(3)]));

  function diff(x, y) {
    return fmt(Math.abs(x - y)) + (x > y ? ' more' : x < y ? ' fewer' : ' equal')
  }
  $('tradeoff').textContent = 'Compared with repeating yesterday, the tree produces ' + diff(tree.false_alarms,
    base.false_alarms) + ' false flags and ' + diff(tree.misses, base.misses) + ' misses. ' + (t === '50' ?
    'Default F1 is slightly lower. Keep the simpler rule as the reference.' :
    'Review staffing and the cost of a missed day before choosing a threshold.');
  let labels = ['Yesterday', '3-day mean', 'Daily change', 'Oct–Feb'];
  barList('importance', Object.values(MODEL.importance).map((v, i) => [labels[i], 100 * v, '']), null, ['Feature',
    'Importance', 'Share', ''
  ], false);
  $('rules').textContent = MODEL.rules;
}

function show(i) {
  view = i;
  $('scope').hidden = i === 3;
  for (let j = 0; j < 4; j++) {
    $('v' + j).classList.toggle('hide', j !== i);
    $('tab' + j).classList.toggle('active', j === i);
    $('tab' + j).setAttribute('aria-pressed', String(j === i))
  }
  render()
}
for (let i = 0; i < 4; i++) $('tab' + i).onclick = () => show(i);
for (let id of ['state', 'city', 'season', 'start', 'end', 'poll', 'coverage']) $(id).onchange = () => {
  if (id === 'state') cities();
  selectedDate = null;
  render()
};

function reset() {
  $('state').value = 'All';
  cities();
  $('city').value = 'All';
  $('season').value = 'All';
  $('poll').value = 'PM2.5';
  $('start').value = '2015-01-01';
  $('end').value = '2020-07-01';
  $('coverage').checked = false;
  selectedDate = null
}
$('reset').onclick = () => {
  reset();
  render()
};
$('scenario').onchange = lab;
$('cutoff').onchange = lab;
$('trace').onclick = () => {
  reset();
  $('city').value = 'Ahmedabad';
  show(1);
  $('anomaly').scrollIntoView({
    block: 'center'
  })
};
$('export').onclick = () => downloadRows(selected,'selected_city_days.csv');
function downloadRows(source,filename) {
  let rows = [COLUMNS, ...source],
    a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([rows.map(x => x.map(v => v ?? '').join(',')).join('\r\n')], {
    type: 'text/csv'
  }));
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000)
};
if (location.hash === '#lab') show(3);
else if (location.hash === '#delhi') {
  $('city').value = 'Delhi';
  show(2)
} else if (location.hash === '#particles') show(1);
else render();
// Recalculate figures when a previously hidden tab is opened at a new width.
let resized, oldWidth = innerWidth;
window.addEventListener('resize', () => {
  if (innerWidth === oldWidth) return;
  oldWidth = innerWidth;
  clearTimeout(resized);
  resized = setTimeout(() => {
    document.querySelectorAll('.chart.js-plotly-plot').forEach(el => {
      if (el.clientWidth) Plotly.relayout(el, {width:el.clientWidth,height:el.clientHeight});
    });
  }, 80);
});
