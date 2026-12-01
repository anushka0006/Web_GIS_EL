
// =====================================================================
// app.js - Clinic Walk Map
// MapLibre GL JS
//
// Modes:
//   server  : pg_tileserv + GeoServer
//   static  : PMTiles
//   geojson : Local GeoJSON files
// =====================================================================


// ---------- 1. SETTINGS -----------------------------------------------

const START_CENTER = [73.794, 18.508];
const START_ZOOM = 13;

const TILESERV = 'http://localhost:7802';
const FEATURESERV = 'http://localhost:9000';
const GEOSERVER = 'http://localhost:8001/geoserver';

const WORKSPACE = 'kothrud_webgis';

const COLOURS = ['#2c7bb6', '#abd9e9', '#fdae61', '#d7191c'];


// ---------- 2. SELECT MAP MODE ----------------------------------------

function pickMode() {
  const fromUrl = new URLSearchParams(location.search).get('mode');

  if (fromUrl) return fromUrl;

  if (location.hostname.endsWith('github.io')) return 'static';

  if (location.port === '8081') return 'server';

  return 'geojson';
}

const MODE = pickMode();

document.getElementById('modeName').textContent = MODE;

if (MODE !== 'server') {
  document.querySelectorAll('.server-only').forEach(el => {
    el.style.display = 'none';
  });
}


// ---------- 3. DATA SOURCES -------------------------------------------

function dataSources() {

  if (MODE === 'server') {
    return {
      hex: {
        id: 'hex',
        src: {
          type: 'geojson',
          data: 'data/hex_r9.geojson'
        }
      },

      services: {
        id: 'services',
        layer: 'public.services',
        src: {
          type: 'vector',
          tiles: [`${TILESERV}/public.services/{z}/{x}/{y}.pbf`]
        }
      },

      area: {
        id: 'area',
        src: {
          type: 'geojson',
          data: 'data/area.geojson'
        }
      }
    };
  }

  if (MODE === 'static') {
    const pm = {
      type: 'vector',
      url: 'pmtiles://' + new URL('data/pune.pmtiles', location.href)
    };

    return {
      hex: { id: 'pm', src: pm, layer: 'hex' },
      services: { id: 'pm', src: pm, layer: 'services' },
      area: { id: 'pm', src: pm, layer: 'area' }
    };
  }

  return {
    hex: {
      id: 'hex',
      src: {
        type: 'geojson',
        data: 'data/hex_r9.geojson'
      }
    },

    services: {
      id: 'services',
      src: {
        type: 'geojson',
        data: 'data/services.geojson'
      }
    },

    area: {
      id: 'area',
      src: {
        type: 'geojson',
        data: 'data/area.geojson'
      }
    }
  };
}


// ---------- 4. PMTILES PROTOCOL ---------------------------------------

if (MODE === 'static') {
  const protocol = new pmtiles.Protocol();
  maplibregl.addProtocol('pmtiles', protocol.tile);
}


// ---------- 5. CREATE MAP --------------------------------------------

const map = new maplibregl.Map({
  container: 'map',
  center: START_CENTER,
  zoom: START_ZOOM,

  style: {
    version: 8,

    sources: {
      osm: {
        type: 'raster',
        tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
        tileSize: 256,
        attribution: '&copy; OpenStreetMap contributors'
      }
    },

    layers: [
      {
        id: 'osm',
        type: 'raster',
        source: 'osm'
      }
    ]
  }
});

map.addControl(new maplibregl.NavigationControl(), 'top-left');
map.addControl(new maplibregl.ScaleControl(), 'bottom-left');


// ---------- 6. ADD LAYERS --------------------------------------------

function addLayer(def, info) {
  if (!map.getSource(info.id)) {
    map.addSource(info.id, info.src);
  }

  def.source = info.id;

  if (info.layer) {
    def['source-layer'] = info.layer;
  }

  map.addLayer(def);
}


// ---------- 7. HEXAGON COLOURS ---------------------------------------

function hexColour(field) {
  return [
    'step',
    ['coalesce', ['get', field], 999],
    COLOURS[0],
    10,
    COLOURS[1],
    15,
    COLOURS[2],
    25,
    COLOURS[3]
  ];
}

let speedField = 'min_senior';


// ---------- 8. LOAD MAP LAYERS ---------------------------------------

map.on('load', () => {
  map.resize();

  const S = dataSources();

  addLayer({
    id: 'hex',
    type: 'fill',
    paint: {
      'fill-color': hexColour(speedField),
      'fill-opacity': 0.6,
      'fill-outline-color': '#ffffff'
    }
  }, S.hex);

  addLayer({
    id: 'area',
    type: 'line',
    paint: {
      'line-color': '#000000',
      'line-width': 3,
      'line-dasharray': [2, 1]
    }
  }, S.area);

  addLayer({
    id: 'services',
    type: 'circle',
    paint: {
      'circle-color': [
        'case',
        ['to-boolean', ['get', 'name']],
        '#1b7837',
        '#e66101'
      ],
      'circle-radius': [
        'case',
        ['to-boolean', ['get', 'name']],
        8,
        5
      ],
      'circle-stroke-color': '#ffffff',
      'circle-stroke-width': 2
    }
  }, S.services);
});


// ---------- 9. HEALTHCARE POPUPS -------------------------------------

map.on('click', 'services', (e) => {
  const p = e.features[0].properties;

  const html = `
    <h3>${p.name || 'Unnamed healthcare place'}</h3>
    Type: ${p.type || '-'}<br>
    ${p.phone ? 'Phone: ' + p.phone + '<br>' : ''}
    ${p.opening_hours ? 'Open: ' + p.opening_hours : ''}
  `;

  new maplibregl.Popup()
    .setLngLat(e.lngLat)
    .setHTML(html)
    .addTo(map);
});


// ---------- 10. HEXAGON POPUPS ---------------------------------------

map.on('click', 'hex', (e) => {
  if (
    map.queryRenderedFeatures(e.point, { layers: ['services'] }).length
  ) {
    return;
  }

  const p = e.features[0].properties;

  const html = `
    <h3>From this area</h3>
    A senior walks about
    <b>${Math.round(p.min_senior)} min</b><br>
    An adult walks about
    <b>${Math.round(p.min_normal)} min</b><br>
    to the nearest clinic
    (${Math.round(p.dist_m)} m).<br>
    ${
      p.pop_source === 'worldpop'
        ? 'People living here: about ' + Math.round(p.pop)
        : 'Building area here: ' + Math.round(p.pop) + ' m²'
    }
  `;

  new maplibregl.Popup()
    .setLngLat(e.lngLat)
    .setHTML(html)
    .addTo(map);
});


// ---------- 11. CLICK CURSOR -----------------------------------------

['services', 'hex'].forEach(id => {
  map.on('mouseenter', id, () => {
    map.getCanvas().style.cursor = 'pointer';
  });

  map.on('mouseleave', id, () => {
    map.getCanvas().style.cursor = '';
  });
});


// ---------- 12. LAYER SWITCHER ---------------------------------------

function toggle(checkboxId, layerId) {
  const checkbox = document.getElementById(checkboxId);

  if (!checkbox) return;

  checkbox.addEventListener('change', (e) => {
    if (map.getLayer(layerId)) {
      map.setLayoutProperty(
        layerId,
        'visibility',
        e.target.checked ? 'visible' : 'none'
      );
    }
  });
}

toggle('chkHex', 'hex');
toggle('chkServices', 'services');
toggle('chkArea', 'area');


// ---------- 13. WALKING SPEED BUTTONS --------------------------------

function setSpeed(field, activeBtn, otherBtn) {
  speedField = field;

  if (map.getLayer('hex')) {
    map.setPaintProperty('hex', 'fill-color', hexColour(field));
  }

  activeBtn.classList.add('active');
  otherBtn.classList.remove('active');
}

const btnSenior = document.getElementById('btnSenior');
const btnNormal = document.getElementById('btnNormal');

if (btnSenior && btnNormal) {
  btnSenior.onclick = () => {
    setSpeed('min_senior', btnSenior, btnNormal);
  };

  btnNormal.onclick = () => {
    setSpeed('min_normal', btnNormal, btnSenior);
  };
}


// ---------- 14. BUILDINGS PERFORMANCE TEST --------------------------

let buildingsStartTime = null;

function removeBuildings() {
  if (map.getLayer('bld')) {
    map.removeLayer('bld');
  }

  if (map.getSource('bld')) {
    map.removeSource('bld');
  }
}

function addBuildingsLayer(how) {

  removeBuildings();

  buildingsStartTime = performance.now();

  if (how === 'wms') {

    map.addSource('bld', {
      type: 'raster',
      tiles: [
        `${GEOSERVER}/${WORKSPACE}/wms?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap` +
        `&LAYERS=${WORKSPACE}:buildings&STYLES=&SRS=EPSG:3857` +
        `&BBOX={bbox-epsg-3857}&WIDTH=256&HEIGHT=256` +
        `&FORMAT=image/png&TRANSPARENT=true`
      ],
      tileSize: 256
    });

    map.addLayer({
      id: 'bld',
      type: 'raster',
      source: 'bld'
    }, 'services');

  }

  else if (how === 'wfs') {

    map.addSource('bld', {
      type: 'geojson',
      data:
        `${GEOSERVER}/${WORKSPACE}/ows?service=WFS&version=2.0.0` +
        `&request=GetFeature&typeNames=${WORKSPACE}:buildings` +
        `&outputFormat=application/json&srsName=EPSG:4326`
    });

    map.addLayer({
      id: 'bld',
      type: 'fill',
      source: 'bld',
      paint: {
        'fill-color': '#555555',
        'fill-opacity': 0.55,
        'fill-outline-color': '#222222'
      }
    }, 'services');

  }

  else if (how === 'mvt') {

    map.addSource('bld', {
      type: 'vector',
      tiles: [
        `${TILESERV}/public.buildings/{z}/{x}/{y}.pbf`
      ],
      minzoom: 0,
      maxzoom: 22
    });

    map.addLayer({
      id: 'bld',
      type: 'fill',
      source: 'bld',
      'source-layer': 'public.buildings',
      paint: {
        'fill-color': '#555555',
        'fill-opacity': 0.55,
        'fill-outline-color': '#222222'
      }
    }, 'services');

  }

  console.log(`Buildings ${how.toUpperCase()} request started`);
}


// ---------- 15. BUILDINGS RADIO CONTROLS -----------------------------

document.querySelectorAll('input[name="bld"]').forEach(radio => {

  radio.addEventListener('change', (e) => {

    const how = e.target.value;

    if (!map.isStyleLoaded()) {
      console.warn('Map is not ready yet.');
      return;
    }

    addBuildingsLayer(how);

  });

});


// ---------- 16. BUILDINGS LOAD TIMING -------------------------------

map.on('idle', () => {

  if (buildingsStartTime !== null && map.getLayer('bld')) {

    const elapsed = performance.now() - buildingsStartTime;

    console.log(
      `Buildings layer ${elapsed.toFixed(2)} ms until map idle`
    );

    buildingsStartTime = null;
  }

});


// ---------- END OF APP.JS --------------------------------------------
