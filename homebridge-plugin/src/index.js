'use strict';

/**
 * Homebridge plugin for Ambientika ventilation units  -  powered by NeuraCell-X(R)
 *
 * Exposes each Ambientika unit as a HomeKit Air Purifier (+ humidity, temperature,
 * air-quality and filter sensors), and surfaces the status of NeuraCell-X(R) - the
 * patent-pending AI Neural Control System - as a dedicated accessory with occupancy
 * sensors for "Radon Protection" and "Dew-Point Block".
 *
 * The plugin talks to the Ambientika MQTT Bridge (or to the local bridge of the
 * Ambientika Local App with HA_DISCOVERY_PROFILE=addon) and uses its topics:
 *   <prefix>/<serial>/state          values of a unit (JSON)
 *   <prefix>/<serial>/availability   online / offline
 *   <prefix>/<serial>/reset_info     role and zone Master of a unit (JSON)
 *   <prefix>/<serial>/set[/<attr>]   commands
 *
 * NeuraCell-X(R) and PhaseCell-X(R) are registered trademarks. Patent pending.
 * GitHub: https://github.com/ambientika-eu/ambientika-mqtt-bridge
 */

const mqtt = require('mqtt');

const PLUGIN_NAME = 'homebridge-ambientika';
const PLATFORM_NAME = 'AmbientikaPlugin';
const NEURACELL_KEY = '__neuracell__';

/** Operating modes the bridge accepts. */
const MODES = [
  'Smart', 'Auto', 'ManualHeatRecovery', 'Night', 'AwayHome', 'Surveillance',
  'TimedExpulsion', 'Expulsion', 'Intake', 'MasterSlaveFlow', 'SlaveMasterFlow', 'Off',
];
/** Modes in which the unit chooses its fan step itself. */
const UNIT_CHOOSES_FAN = new Set(['Smart', 'Auto', 'Night', 'AwayHome', 'Surveillance']);

/** One tap in the Home app can write several characteristics; they are sent as one command. */
const COLLECT_MS = 400;
/** After a command the tile shows what was sent until the unit reports it, at most this long. */
const HOLD_MS = 120000;
/** A new unit waits this long for its room name from the bridge before it is created. */
const NAME_WAIT_MS = 2000;

// HAP status "service communication failure": the Home app shows "No Response".
const HAP_NO_RESPONSE = -70402;

function isMode(mode) {
  return MODES.includes(mode);
}

/** Fan step of the unit as a HomeKit rotation speed. Night and Turbo are steps the unit chooses itself. */
function fanPercent(fanSpeed) {
  if (fanSpeed === 'Low' || fanSpeed === 'Night') return 33;
  if (fanSpeed === 'High' || fanSpeed === 'Turbo') return 100;
  return 66;
}

/** HomeKit rotation speed (1-100) as a fan step. */
function fanStep(percent) {
  if (percent <= 33) return 'Low';
  if (percent <= 66) return 'Medium';
  return 'High';
}

/**
 * The command for what was asked in the Home app, or null if nothing has to be sent.
 *
 * @param {string|undefined} currentMode operating mode the unit runs in
 * @param {string|undefined} lastMode    last mode other than Off seen on this unit
 * @param {{active?: boolean, auto?: boolean, percent?: number}} wanted
 * @returns {{operating_mode?: string, fan_speed?: string}|null}
 */
function decide(currentMode, lastMode, wanted) {
  const known = isMode(currentMode);
  const lastUsable = isMode(lastMode) && lastMode !== 'Off';

  // Off wins over everything written with it (a slider pulled to 0 writes speed 0 and inactive).
  if (wanted.active === false || (wanted.percent === 0 && wanted.active !== true)) {
    return currentMode === 'Off' ? null : { operating_mode: 'Off' };
  }
  // Automatic: the unit chooses its fan step itself. That is Smart, unless it runs in Auto already.
  if (wanted.auto === true) {
    return currentMode === 'Auto' ? null : (currentMode === 'Smart' ? null : { operating_mode: 'Smart' });
  }
  // A fixed fan step: out of a mode in which the unit chooses the step into manual heat recovery;
  // a unit that is off runs in its last manual mode again.
  if (typeof wanted.percent === 'number' && wanted.percent > 0) {
    const fan = fanStep(wanted.percent);
    let mode = currentMode;
    if (!known || UNIT_CHOOSES_FAN.has(mode)) {
      mode = 'ManualHeatRecovery';
    } else if (mode === 'Off') {
      mode = lastUsable && !UNIT_CHOOSES_FAN.has(lastMode) ? lastMode : 'ManualHeatRecovery';
    }
    return mode === currentMode ? { fan_speed: fan } : { operating_mode: mode, fan_speed: fan };
  }
  // Manual without a fan step.
  if (wanted.auto === false) {
    return !known || currentMode === 'Off' || UNIT_CHOOSES_FAN.has(currentMode)
      ? { operating_mode: 'ManualHeatRecovery' }
      : null;
  }
  // On: back to the last mode, Smart when there is none.
  if (wanted.active === true) {
    return !known || currentMode === 'Off' ? { operating_mode: lastUsable ? lastMode : 'Smart' } : null;
  }
  return null;
}

/** Serial number at the end of "Room name (SERIAL)", as the bridge names a zone Master. */
function serialOfZoneMaster(text) {
  const m = /\(([^()\s]+)\)\s*$/.exec(typeof text === 'string' ? text : '');
  return m ? m[1] : null;
}

class AmbientikaPlugin {
  constructor(log, config, api) {
    this.log = log;
    this.config = config || {};
    this.api = api;
    this.accessories = new Map();   // serial -> platform accessory
    this.units = new Map();         // serial -> what the plugin knows about the unit
    this.names = new Map();         // serial -> room name from the bridge
    this.waiting = new Map();       // serial -> timer of a unit waiting for its name
    this.mqttClient = null;
    this.bridgeOnline = true;

    this.mqttHost = this.config.mqttHost || 'localhost';
    this.mqttPort = this.config.mqttPort || 1883;
    this.mqttUsername = this.config.mqttUsername || null;
    this.mqttPassword = this.config.mqttPassword || null;
    this.topicPrefix = this.config.topicPrefix || 'ambientika';
    this.discoveryPrefix = this.config.discoveryPrefix || 'homeassistant';

    if (api) {
      api.on('didFinishLaunching', () => {
        this.connectMQTT();
      });
      api.on('shutdown', () => {
        for (const t of this.waiting.values()) clearTimeout(t);
        for (const u of this.units.values()) clearTimeout(u.timer);
        if (this.mqttClient) this.mqttClient.end();
      });
    }
  }

  unit(serial) {
    let u = this.units.get(serial);
    if (!u) {
      u = { state: null, online: true, master: null, wanted: null, timer: null, hold: null };
      this.units.set(serial, u);
    }
    return u;
  }

  connectMQTT() {
    const options = {
      host: this.mqttHost,
      port: this.mqttPort,
      clientId: 'homebridge-ambientika-' + Math.random().toString(16).slice(2),
    };
    if (this.mqttUsername) options.username = this.mqttUsername;
    if (this.mqttPassword) options.password = this.mqttPassword;

    this.mqttClient = mqtt.connect(options);

    this.mqttClient.on('connect', () => {
      this.log.info('Connected to MQTT broker at ' + this.mqttHost + ':' + this.mqttPort +
                    ' - powered by NeuraCell-X® (patent-pending)');
      const p = this.topicPrefix;
      // Room names first, so that a new unit is created with its name.
      this.mqttClient.subscribe(this.discoveryPrefix + '/button/+/config', { qos: 1 });
      this.mqttClient.subscribe(p + '/+/reset_info', { qos: 1 });
      this.mqttClient.subscribe(p + '/+/availability', { qos: 1 });
      // '+/state' also matches 'neuracell/state'.
      this.mqttClient.subscribe(p + '/+/state', { qos: 1 });
      this.log.info('Subscribed to ' + p + '/+/state');
    });

    this.mqttClient.on('message', (topic, message) => {
      try {
        this.onMessage(topic, message.toString());
      } catch (e) {
        this.log.warn('Message on ' + topic + ' not handled: ' + e.message);
      }
    });

    this.mqttClient.on('error', (err) => {
      this.log.error('MQTT error: ' + err.message);
    });

    this.mqttClient.on('reconnect', () => {
      this.log.info('Reconnecting to MQTT broker...');
    });
  }

  onMessage(topic, text) {
    if (topic.startsWith(this.discoveryPrefix + '/')) {
      this.takeName(text);
      return;
    }
    const prefix = this.topicPrefix + '/';
    if (!topic.startsWith(prefix)) return;
    const parts = topic.slice(prefix.length).split('/');
    if (parts.length !== 2) return;
    const [serial, kind] = parts;

    if (kind === 'availability') {
      const online = text.trim() !== 'offline';
      if (serial === 'bridge') {
        this.bridgeOnline = online;
        for (const s of this.units.keys()) this.showAvailability(s);
      } else if (serial !== 'neuracell') {
        this.unit(serial).online = online;
        this.showAvailability(serial);
      }
      return;
    }
    if (kind === 'reset_info') {
      if (serial === 'bridge' || serial === 'neuracell') return;
      let info;
      try { info = JSON.parse(text); } catch (e) { return; }
      this.unit(serial).master = info && info.zone_master ? serialOfZoneMaster(info.zone_master) : null;
      return;
    }
    if (kind !== 'state') return;

    let state;
    try {
      state = JSON.parse(text);
    } catch (e) {
      this.log.warn('Failed to parse state message for ' + serial + ': ' + e.message);
      return;
    }
    if (!state || typeof state !== 'object') return;
    if (serial === 'neuracell') {
      this.updateNeuraCell(state);
      return;
    }
    if (serial === 'bridge') return;
    this.updateAccessory(serial, state);
  }

  /** Room name of a unit, from the bridge's Home Assistant discovery (one button per unit). */
  takeName(text) {
    let cfg;
    try { cfg = JSON.parse(text); } catch (e) { return; }
    const dev = cfg && cfg.device;
    const serial = dev && Array.isArray(dev.identifiers) ? dev.identifiers[0] : null;
    if (typeof serial === 'string' && typeof dev.name === 'string' && dev.name.trim()) {
      this.names.set(serial, dev.name.trim());
    }
  }

  updateAccessory(serial, state) {
    const u = this.unit(serial);
    u.state = state;
    if (isMode(state.operating_mode) && state.operating_mode !== 'Off') {
      u.lastMode = state.operating_mode;
    }

    if (!this.accessories.has(serial)) {
      // A new unit: wait a moment for its room name, then create it.
      if (!this.names.has(serial) && !u.created) {
        if (!this.waiting.has(serial)) {
          this.waiting.set(serial, setTimeout(() => {
            this.waiting.delete(serial);
            if (!this.accessories.has(serial)) this.createAccessory(serial);
            this.showAvailability(serial);
          }, NAME_WAIT_MS));
        }
        return;
      }
      this.createAccessory(serial);
    }
    this.showAvailability(serial);
  }

  createAccessory(serial) {
    const u = this.unit(serial);
    u.created = true;
    const name = this.names.get(serial) || ('Ambientika ' + serial);
    this.log.info('Discovered new Ambientika device: ' + serial + ' (' + name + ')');
    const uuid = this.api.hap.uuid.generate(serial);
    const accessory = new this.api.platformAccessory(name, uuid, this.api.hap.Categories.AIR_PURIFIER);
    accessory.context.serial = serial;
    this.setupServices(accessory, serial);
    this.api.registerPlatformAccessories(PLUGIN_NAME, PLATFORM_NAME, [accessory]);
    this.accessories.set(serial, accessory);
  }

  // -------------------------------------------------------------------------
  // NeuraCell-X(R) status accessory
  // -------------------------------------------------------------------------
  updateNeuraCell(state) {
    const Characteristic = this.api.hap.Characteristic;
    const Service = this.api.hap.Service;

    let accessory = this.accessories.get(NEURACELL_KEY);
    if (!accessory) {
      this.log.info('Creating NeuraCell-X® status accessory');
      const uuid = this.api.hap.uuid.generate('ambientika-neuracell-x');
      accessory = new this.api.platformAccessory(
        'NeuraCell-X',
        uuid,
        this.api.hap.Categories.SENSOR
      );
      accessory.context.serial = NEURACELL_KEY;

      accessory.addService(Service.OccupancySensor, 'Radon Protection', 'radon');
      accessory.addService(Service.OccupancySensor, 'Dew-Point Block', 'dewpoint');

      const info = accessory.getService(Service.AccessoryInformation);
      info
        .setCharacteristic(Characteristic.Manufacturer, 'Ambientika / SUEDWIND')
        .setCharacteristic(Characteristic.Model, 'NeuraCell-X® AI Neural Control System (patent-pending)')
        .setCharacteristic(Characteristic.SerialNumber, 'neuracell-x');

      this.api.registerPlatformAccessories(PLUGIN_NAME, PLATFORM_NAME, [accessory]);
      this.accessories.set(NEURACELL_KEY, accessory);
    }

    // The local bridge of the Ambientika Local App names the two fields differently.
    const radon = state.radon_protection !== undefined ? state.radon_protection : state.radonProtectionActive;
    const dew = state.dewpoint_block !== undefined ? state.dewpoint_block : state.ventilationBlockedDewpoint;
    const radonSvc = accessory.getServiceById(Service.OccupancySensor, 'radon');
    if (radonSvc && radon !== undefined) {
      radonSvc.updateCharacteristic(Characteristic.OccupancyDetected, radon ? 1 : 0);
    }
    const dewSvc = accessory.getServiceById(Service.OccupancySensor, 'dewpoint');
    if (dewSvc && dew !== undefined) {
      dewSvc.updateCharacteristic(Characteristic.OccupancyDetected, dew ? 1 : 0);
    }
    this.log.debug('NeuraCell-X update: radon_protection=' + radon + ' dewpoint_block=' + dew);
  }

  // -------------------------------------------------------------------------
  // Unit accessory
  // -------------------------------------------------------------------------
  setupServices(accessory, serial) {
    const Characteristic = this.api.hap.Characteristic;
    const Service = this.api.hap.Service;

    // Air Purifier Service (main control)
    let purifierService = accessory.getService(Service.AirPurifier);
    if (!purifierService) {
      purifierService = accessory.addService(Service.AirPurifier, 'Ventilation');
    }

    purifierService.getCharacteristic(Characteristic.Active)
      .onSet((value) => this.want(serial, { active: !!value }));

    purifierService.getCharacteristic(Characteristic.TargetAirPurifierState)
      .onSet((value) => this.want(serial, { auto: value === 1 }));

    purifierService.getCharacteristic(Characteristic.RotationSpeed)
      .setProps({ minValue: 0, maxValue: 100, minStep: 1 })
      .onSet((value) => this.want(serial, { percent: Number(value) }));

    // Humidity Sensor
    if (!accessory.getService(Service.HumiditySensor)) {
      accessory.addService(Service.HumiditySensor, 'Humidity');
    }

    // Temperature Sensor (the sensor sits in the unit at the room side)
    if (!accessory.getService(Service.TemperatureSensor)) {
      accessory.addService(Service.TemperatureSensor, 'Temperature');
    }

    // Air Quality Sensor
    if (!accessory.getService(Service.AirQualitySensor)) {
      accessory.addService(Service.AirQualitySensor, 'Air Quality');
    }

    // Filter Maintenance
    if (!accessory.getService(Service.FilterMaintenance)) {
      accessory.addService(Service.FilterMaintenance, 'Filter');
    }

    // Info Service
    const infoService = accessory.getService(Service.AccessoryInformation);
    infoService
      .setCharacteristic(Characteristic.Manufacturer, 'Ambientika / SUEDWIND')
      .setCharacteristic(Characteristic.Model, 'Ambientika Ventilation Unit')
      .setCharacteristic(Characteristic.SerialNumber, serial);
  }

  /** What the Home app asked for. Writes of one tap are collected and sent as one command. */
  want(serial, part) {
    const u = this.unit(serial);
    if (!this.bridgeOnline || !u.online) {
      throw new this.api.hap.HapStatusError(HAP_NO_RESPONSE);
    }
    u.wanted = Object.assign(u.wanted || {}, part);
    clearTimeout(u.timer);
    u.timer = setTimeout(() => {
      const wanted = u.wanted;
      u.wanted = null;
      try {
        this.send(serial, wanted);
      } catch (e) {
        this.log.error('Command for ' + serial + ' not sent: ' + e.message);
      }
    }, COLLECT_MS);
  }

  send(serial, wanted) {
    const u = this.unit(serial);
    // What the tile shows now: a command sent just before counts, also while the unit has not reported it yet.
    const shown = this.shownOf(u);
    const current = shown ? shown.operating_mode : undefined;
    const last = u.lastMode || (u.state ? u.state.last_operating_mode : undefined);
    const cmd = decide(current, last, wanted || {});
    if (!cmd) {
      this.showState(serial);
      return;
    }
    // A coupled Slave runs with its zone Master: the command belongs on the Master.
    const target = u.master && u.master !== serial ? u.master : serial;
    if (target !== serial) {
      this.log.info(serial + ' is a Slave, command goes to its zone Master ' + target);
    }
    // One topic per attribute, the mode first: this is understood by the Ambientika MQTT Bridge
    // and by the local bridge of the Ambientika Local App alike.
    if (cmd.operating_mode !== undefined) {
      this.publish(this.topicPrefix + '/' + target + '/set/operating_mode', cmd.operating_mode);
    }
    if (cmd.fan_speed !== undefined) {
      this.publish(this.topicPrefix + '/' + target + '/set/fan_speed', cmd.fan_speed);
    }
    const hold = { until: Date.now() + HOLD_MS, mode: cmd.operating_mode, fan: cmd.fan_speed };
    for (const s of new Set([serial, target])) {
      this.unit(s).hold = Object.assign({}, hold);
      this.showState(s);
    }
  }

  /** The unit's state with a command that was sent and is not reported yet laid over it. */
  shownOf(u) {
    if (!u.state) return null;
    const h = u.hold;
    if (!h) return u.state;
    const reported = (h.mode === undefined || u.state.operating_mode === h.mode) &&
                     (h.fan === undefined || u.state.fan_speed === h.fan);
    if (reported || Date.now() >= h.until) {
      u.hold = null;
      return u.state;
    }
    const shown = Object.assign({}, u.state);
    if (h.mode !== undefined) shown.operating_mode = h.mode;
    if (h.fan !== undefined) shown.fan_speed = h.fan;
    return shown;
  }

  showAvailability(serial) {
    const accessory = this.accessories.get(serial);
    if (!accessory || serial === NEURACELL_KEY) return;
    const u = this.unit(serial);
    if (this.bridgeOnline && u.online) {
      this.showState(serial);
      return;
    }
    // "No Response" in the Home app instead of values that are no longer true.
    const Characteristic = this.api.hap.Characteristic;
    const purifierService = accessory.getService(this.api.hap.Service.AirPurifier);
    if (purifierService) {
      purifierService.getCharacteristic(Characteristic.Active)
        .updateValue(new this.api.hap.HapStatusError(HAP_NO_RESPONSE));
    }
  }

  showState(serial) {
    const accessory = this.accessories.get(serial);
    if (!accessory) return;
    const u = this.unit(serial);
    if (!this.bridgeOnline || !u.online) return;
    const shown = this.shownOf(u);
    if (shown) this.updateServices(accessory, shown, serial);
  }

  updateServices(accessory, state, serial) {
    const Characteristic = this.api.hap.Characteristic;
    const Service = this.api.hap.Service;

    // Air Purifier
    const purifierService = accessory.getService(Service.AirPurifier);
    if (purifierService && typeof state.operating_mode === 'string') {
      const mode = state.operating_mode;
      const isActive = mode !== 'Off';
      purifierService.updateCharacteristic(Characteristic.Active, isActive ? 1 : 0);
      // Surveillance: the unit waits with the flap closed until the humidity threshold is passed.
      purifierService.updateCharacteristic(
        Characteristic.CurrentAirPurifierState,
        !isActive ? 0 : (mode === 'Surveillance' ? 1 : 2)
      );
      // Automatic stands for the modes in which the unit chooses its fan step itself.
      purifierService.updateCharacteristic(
        Characteristic.TargetAirPurifierState,
        mode === 'Smart' || mode === 'Auto' ? 1 : 0
      );
      if (isActive) {
        purifierService.updateCharacteristic(Characteristic.RotationSpeed, fanPercent(state.fan_speed));
      }
    }

    // Humidity
    const humidityService = accessory.getService(Service.HumiditySensor);
    if (humidityService && typeof state.humidity === 'number') {
      humidityService.updateCharacteristic(
        Characteristic.CurrentRelativeHumidity,
        Math.min(100, Math.max(0, state.humidity))
      );
    }

    // Temperature
    const tempService = accessory.getService(Service.TemperatureSensor);
    if (tempService && typeof state.temperature === 'number') {
      tempService.updateCharacteristic(Characteristic.CurrentTemperature, state.temperature);
    }

    // Air Quality: the bridge reports 4 (very good) to 0 (bad), HomeKit 1 (excellent) to 5 (poor)
    const aqService = accessory.getService(Service.AirQualitySensor);
    if (aqService) {
      const n = state.air_quality_num;
      aqService.updateCharacteristic(
        Characteristic.AirQuality,
        typeof n === 'number' && n >= 0 && n <= 4 ? 5 - n : 0
      );
    }

    // Filter: 0 good, 1 medium, 2 bad (maintenance due)
    const filterService = accessory.getService(Service.FilterMaintenance);
    if (filterService && typeof state.filter_status_num === 'number') {
      const n = state.filter_status_num;
      filterService.updateCharacteristic(Characteristic.FilterChangeIndication, n >= 2 ? 1 : 0);
      filterService.updateCharacteristic(Characteristic.FilterLifeLevel, n >= 2 ? 0 : (n === 1 ? 50 : 100));
    }
  }

  publish(topic, payload) {
    if (!this.mqttClient) throw new Error('no connection to the MQTT broker');
    this.mqttClient.publish(topic, String(payload), { qos: 1 }, (err) => {
      if (err) {
        this.log.error('Failed to publish command: ' + err.message);
      } else {
        this.log.debug('Command published: ' + topic + ' = ' + payload);
      }
    });
  }

  /** A unit Homebridge restores from its cache: the handlers have to be attached again. */
  configureAccessory(accessory) {
    const serial = accessory.context.serial;
    this.accessories.set(serial, accessory);
    if (serial && serial !== NEURACELL_KEY) {
      this.unit(serial).created = true;
      this.setupServices(accessory, serial);
    }
  }
}

module.exports = (api) => {
  api.registerPlatform(PLUGIN_NAME, PLATFORM_NAME, AmbientikaPlugin);
};
module.exports.AmbientikaPlugin = AmbientikaPlugin;
module.exports.logic = { MODES, UNIT_CHOOSES_FAN, decide, fanPercent, fanStep, serialOfZoneMaster };
