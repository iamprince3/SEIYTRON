/* Generated from explicitly synthetic ledger fixtures, not measured PLC data. */
const SEIYTRON_SYNTHETIC_FIXTURE = {
  "schema_version": 1,
  "mode": "SYNTHETIC_FIXTURE",
  "report": {
    "source_mode": "SYNTHETIC_FIXTURE",
    "training_only": true,
    "batch": {
      "run_id": "fixture-ui-v3",
      "batch_id": 1,
      "recipe": 1,
      "first_ms": 1700000001000,
      "last_ms": 1700000006500,
      "terminal_state": 110,
      "eligible": 1,
      "hold_reason": "",
      "gap": 0,
      "fault_seen": 0,
      "started": 1,
      "disposition": "RELEASED",
      "terminal": {
        "ack": false,
        "batch_complete": true,
        "batch_id": 1,
        "batch_sec": 65.0,
        "captured_ms": 1700000006500,
        "energy_kWh": 0.3,
        "fault_active": 0,
        "fault_latched": 0,
        "filled_L": 20,
        "filled_units": 40,
        "heartbeat": 13,
        "holding_L": 0.0,
        "input_L": 20,
        "mass_error_L": 0.0,
        "permit": false,
        "quality": "GOOD",
        "reactor_L": 0.0,
        "recipe": 1,
        "recipe_locked": true,
        "rpm": 0.0,
        "run_id": "fixture-ui-v3",
        "sim_sec": 65.0,
        "source": "SYNTHETIC_FIXTURE",
        "state": 110,
        "temp_C": 22.0,
        "waste_L": 0.0
      }
    },
    "metrics": {
      "observed_samples": 12,
      "released_units": 40,
      "dispatched": 10,
      "available": 30,
      "units_per_sim_hour": 2215.3846153846152,
      "model_kWh_per_unit": 0.0075
    },
    "events": [
      {
        "id": 2,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000001000,
        "kind": "BATCH_OBSERVED",
        "detail": {
          "heartbeat": 2,
          "start_verified": true
        }
      },
      {
        "id": 3,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000001000,
        "kind": "STATE",
        "detail": {
          "heartbeat": 2,
          "to": "PRECHECK"
        }
      },
      {
        "id": 4,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000001500,
        "kind": "STATE",
        "detail": {
          "heartbeat": 3,
          "to": "CHARGE_A"
        }
      },
      {
        "id": 5,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000002000,
        "kind": "STATE",
        "detail": {
          "heartbeat": 4,
          "to": "CHARGE_B"
        }
      },
      {
        "id": 6,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000002500,
        "kind": "STATE",
        "detail": {
          "heartbeat": 5,
          "to": "HEATING"
        }
      },
      {
        "id": 7,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000003000,
        "kind": "STATE",
        "detail": {
          "heartbeat": 6,
          "to": "MIXING"
        }
      },
      {
        "id": 8,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000003500,
        "kind": "STATE",
        "detail": {
          "heartbeat": 7,
          "to": "HOLDING"
        }
      },
      {
        "id": 9,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000004000,
        "kind": "STATE",
        "detail": {
          "heartbeat": 8,
          "to": "COOLING"
        }
      },
      {
        "id": 10,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000004500,
        "kind": "STATE",
        "detail": {
          "heartbeat": 9,
          "to": "TRANSFER"
        }
      },
      {
        "id": 11,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000005000,
        "kind": "STATE",
        "detail": {
          "heartbeat": 10,
          "to": "FILLING"
        }
      },
      {
        "id": 12,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000006000,
        "kind": "STATE",
        "detail": {
          "heartbeat": 12,
          "to": "CLEANING"
        }
      },
      {
        "id": 13,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000006500,
        "kind": "STATE",
        "detail": {
          "heartbeat": 13,
          "to": "COMPLETE"
        }
      },
      {
        "id": 14,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000006500,
        "kind": "TERMINAL",
        "detail": {
          "eligible": true,
          "heartbeat": 13,
          "issues": [],
          "state": "COMPLETE"
        }
      },
      {
        "id": 15,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000008000,
        "kind": "SIMULATED_QA_RELEASE",
        "detail": {
          "reviewer": "DEMO-QA",
          "units": 40
        }
      },
      {
        "id": 16,
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "at_ms": 1700000009000,
        "kind": "SIMULATED_DISPATCH",
        "detail": {
          "dealer": "DEMO-DEALER-A",
          "qty": 10,
          "shipment": "DEMO-SHIP-UI"
        }
      }
    ],
    "labels": [
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-001",
        "shipment_id": "DEMO-SHIP-UI"
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-002",
        "shipment_id": "DEMO-SHIP-UI"
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-003",
        "shipment_id": "DEMO-SHIP-UI"
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-004",
        "shipment_id": "DEMO-SHIP-UI"
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-005",
        "shipment_id": "DEMO-SHIP-UI"
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-006",
        "shipment_id": "DEMO-SHIP-UI"
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-007",
        "shipment_id": "DEMO-SHIP-UI"
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-008",
        "shipment_id": "DEMO-SHIP-UI"
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-009",
        "shipment_id": "DEMO-SHIP-UI"
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-010",
        "shipment_id": "DEMO-SHIP-UI"
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-011",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-012",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-013",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-014",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-015",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-016",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-017",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-018",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-019",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-020",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-021",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-022",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-023",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-024",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-025",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-026",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-027",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-028",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-029",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-030",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-031",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-032",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-033",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-034",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-035",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-036",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-037",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-038",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-039",
        "shipment_id": null
      },
      {
        "serial": "DEMO-aecdb175887f5eb785f05cf4-1-040",
        "shipment_id": null
      }
    ],
    "shipments": [
      {
        "shipment_id": "DEMO-SHIP-UI",
        "run_id": "fixture-ui-v3",
        "batch_id": 1,
        "dealer": "DEMO-DEALER-A",
        "qty": 10,
        "at_ms": 1700000009000
      }
    ],
    "report_sha256": "22ece017aa5cef8249b4c2fe4bc925ed0b3e8c5798262fdbbd96037283fd5c6a"
  },
  "current": {
    "run_id": "fixture-ui-v3",
    "source": "SYNTHETIC_FIXTURE",
    "quality": "GOOD",
    "captured_ms": 1700000006500,
    "state": 110,
    "batch_id": 1,
    "recipe": 1,
    "heartbeat": 13,
    "sim_sec": 65.0,
    "batch_sec": 65.0,
    "filled_units": 40,
    "input_L": 20,
    "filled_L": 20,
    "reactor_L": 0.0,
    "holding_L": 0.0,
    "waste_L": 0.0,
    "mass_error_L": 0.0,
    "energy_kWh": 0.3,
    "temp_C": 22.0,
    "rpm": 0.0,
    "fault_active": 0,
    "fault_latched": 0,
    "recipe_locked": true,
    "batch_complete": true,
    "permit": false,
    "ack": false
  },
  "diagnosis": {
    "status": "OBSERVED_RULE",
    "heartbeat": 13,
    "state": "COMPLETE",
    "captured_ms": 1700000006500,
    "reasons": [],
    "unknown_bits": 0,
    "permit": false,
    "note": "Rule interpretation of captured tags; not a predictive diagnosis or an authorization to operate."
  },
  "samples": [
    {
      "run_id": "fixture-ui-v3",
      "source": "SYNTHETIC_FIXTURE",
      "quality": "GOOD",
      "captured_ms": 1700000001000,
      "state": 10,
      "batch_id": 1,
      "recipe": 1,
      "heartbeat": 2,
      "sim_sec": 10.0,
      "batch_sec": 10.0,
      "filled_units": 0,
      "input_L": 0.0,
      "filled_L": 0.0,
      "reactor_L": 0.0,
      "holding_L": 0.0,
      "waste_L": 0.0,
      "mass_error_L": 0.0,
      "energy_kWh": 0.0,
      "temp_C": 22.0,
      "rpm": 0.0,
      "fault_active": 0,
      "fault_latched": 0,
      "recipe_locked": true,
      "batch_complete": false,
      "permit": true,
      "ack": false
    },
    {
      "run_id": "fixture-ui-v3",
      "source": "SYNTHETIC_FIXTURE",
      "quality": "GOOD",
      "captured_ms": 1700000001500,
      "state": 20,
      "batch_id": 1,
      "recipe": 1,
      "heartbeat": 3,
      "sim_sec": 15.0,
      "batch_sec": 15.0,
      "filled_units": 0,
      "input_L": 8,
      "filled_L": 0.0,
      "reactor_L": 8,
      "holding_L": 0.0,
      "waste_L": 0.0,
      "mass_error_L": 0.0,
      "energy_kWh": 0.0,
      "temp_C": 22.0,
      "rpm": 0.0,
      "fault_active": 0,
      "fault_latched": 0,
      "recipe_locked": true,
      "batch_complete": false,
      "permit": true,
      "ack": false
    },
    {
      "run_id": "fixture-ui-v3",
      "source": "SYNTHETIC_FIXTURE",
      "quality": "GOOD",
      "captured_ms": 1700000002000,
      "state": 30,
      "batch_id": 1,
      "recipe": 1,
      "heartbeat": 4,
      "sim_sec": 20.0,
      "batch_sec": 20.0,
      "filled_units": 0,
      "input_L": 20,
      "filled_L": 0.0,
      "reactor_L": 20,
      "holding_L": 0.0,
      "waste_L": 0.0,
      "mass_error_L": 0.0,
      "energy_kWh": 0.0,
      "temp_C": 22.0,
      "rpm": 0.0,
      "fault_active": 0,
      "fault_latched": 0,
      "recipe_locked": true,
      "batch_complete": false,
      "permit": true,
      "ack": false
    },
    {
      "run_id": "fixture-ui-v3",
      "source": "SYNTHETIC_FIXTURE",
      "quality": "GOOD",
      "captured_ms": 1700000002500,
      "state": 40,
      "batch_id": 1,
      "recipe": 1,
      "heartbeat": 5,
      "sim_sec": 25.0,
      "batch_sec": 25.0,
      "filled_units": 0,
      "input_L": 20,
      "filled_L": 0.0,
      "reactor_L": 20,
      "holding_L": 0.0,
      "waste_L": 0.0,
      "mass_error_L": 0.0,
      "energy_kWh": 0.04,
      "temp_C": 28.5,
      "rpm": 100,
      "fault_active": 0,
      "fault_latched": 0,
      "recipe_locked": true,
      "batch_complete": false,
      "permit": true,
      "ack": false
    },
    {
      "run_id": "fixture-ui-v3",
      "source": "SYNTHETIC_FIXTURE",
      "quality": "GOOD",
      "captured_ms": 1700000003000,
      "state": 50,
      "batch_id": 1,
      "recipe": 1,
      "heartbeat": 6,
      "sim_sec": 30.0,
      "batch_sec": 30.0,
      "filled_units": 0,
      "input_L": 20,
      "filled_L": 0.0,
      "reactor_L": 20,
      "holding_L": 0.0,
      "waste_L": 0.0,
      "mass_error_L": 0.0,
      "energy_kWh": 0.12,
      "temp_C": 30,
      "rpm": 200,
      "fault_active": 0,
      "fault_latched": 0,
      "recipe_locked": true,
      "batch_complete": false,
      "permit": true,
      "ack": false
    },
    {
      "run_id": "fixture-ui-v3",
      "source": "SYNTHETIC_FIXTURE",
      "quality": "GOOD",
      "captured_ms": 1700000003500,
      "state": 60,
      "batch_id": 1,
      "recipe": 1,
      "heartbeat": 7,
      "sim_sec": 35.0,
      "batch_sec": 35.0,
      "filled_units": 0,
      "input_L": 20,
      "filled_L": 0.0,
      "reactor_L": 20,
      "holding_L": 0.0,
      "waste_L": 0.0,
      "mass_error_L": 0.0,
      "energy_kWh": 0.17,
      "temp_C": 30,
      "rpm": 200,
      "fault_active": 0,
      "fault_latched": 0,
      "recipe_locked": true,
      "batch_complete": false,
      "permit": true,
      "ack": false
    },
    {
      "run_id": "fixture-ui-v3",
      "source": "SYNTHETIC_FIXTURE",
      "quality": "GOOD",
      "captured_ms": 1700000004000,
      "state": 70,
      "batch_id": 1,
      "recipe": 1,
      "heartbeat": 8,
      "sim_sec": 40.0,
      "batch_sec": 40.0,
      "filled_units": 0,
      "input_L": 20,
      "filled_L": 0.0,
      "reactor_L": 20,
      "holding_L": 0.0,
      "waste_L": 0.0,
      "mass_error_L": 0.0,
      "energy_kWh": 0.22,
      "temp_C": 27,
      "rpm": 150,
      "fault_active": 0,
      "fault_latched": 0,
      "recipe_locked": true,
      "batch_complete": false,
      "permit": true,
      "ack": false
    },
    {
      "run_id": "fixture-ui-v3",
      "source": "SYNTHETIC_FIXTURE",
      "quality": "GOOD",
      "captured_ms": 1700000004500,
      "state": 80,
      "batch_id": 1,
      "recipe": 1,
      "heartbeat": 9,
      "sim_sec": 45.0,
      "batch_sec": 45.0,
      "filled_units": 0,
      "input_L": 20,
      "filled_L": 0.0,
      "reactor_L": 6,
      "holding_L": 14,
      "waste_L": 0.0,
      "mass_error_L": 0.0,
      "energy_kWh": 0.23,
      "temp_C": 25,
      "rpm": 0.0,
      "fault_active": 0,
      "fault_latched": 0,
      "recipe_locked": true,
      "batch_complete": false,
      "permit": true,
      "ack": false
    },
    {
      "run_id": "fixture-ui-v3",
      "source": "SYNTHETIC_FIXTURE",
      "quality": "GOOD",
      "captured_ms": 1700000005000,
      "state": 90,
      "batch_id": 1,
      "recipe": 1,
      "heartbeat": 10,
      "sim_sec": 50.0,
      "batch_sec": 50.0,
      "filled_units": 20,
      "input_L": 20,
      "filled_L": 10,
      "reactor_L": 0.0,
      "holding_L": 10,
      "waste_L": 0.0,
      "mass_error_L": 0.0,
      "energy_kWh": 0.25,
      "temp_C": 22.0,
      "rpm": 0.0,
      "fault_active": 0,
      "fault_latched": 0,
      "recipe_locked": true,
      "batch_complete": false,
      "permit": true,
      "ack": false
    },
    {
      "run_id": "fixture-ui-v3",
      "source": "SYNTHETIC_FIXTURE",
      "quality": "GOOD",
      "captured_ms": 1700000005500,
      "state": 90,
      "batch_id": 1,
      "recipe": 1,
      "heartbeat": 11,
      "sim_sec": 55.0,
      "batch_sec": 55.0,
      "filled_units": 40,
      "input_L": 20,
      "filled_L": 20,
      "reactor_L": 0.0,
      "holding_L": 0.0,
      "waste_L": 0.0,
      "mass_error_L": 0.0,
      "energy_kWh": 0.27,
      "temp_C": 22.0,
      "rpm": 0.0,
      "fault_active": 0,
      "fault_latched": 0,
      "recipe_locked": true,
      "batch_complete": false,
      "permit": true,
      "ack": false
    },
    {
      "run_id": "fixture-ui-v3",
      "source": "SYNTHETIC_FIXTURE",
      "quality": "GOOD",
      "captured_ms": 1700000006000,
      "state": 100,
      "batch_id": 1,
      "recipe": 1,
      "heartbeat": 12,
      "sim_sec": 60.0,
      "batch_sec": 60.0,
      "filled_units": 40,
      "input_L": 20,
      "filled_L": 20,
      "reactor_L": 0.0,
      "holding_L": 0.0,
      "waste_L": 0.0,
      "mass_error_L": 0.0,
      "energy_kWh": 0.29,
      "temp_C": 22.0,
      "rpm": 0.0,
      "fault_active": 0,
      "fault_latched": 0,
      "recipe_locked": true,
      "batch_complete": false,
      "permit": true,
      "ack": false
    },
    {
      "run_id": "fixture-ui-v3",
      "source": "SYNTHETIC_FIXTURE",
      "quality": "GOOD",
      "captured_ms": 1700000006500,
      "state": 110,
      "batch_id": 1,
      "recipe": 1,
      "heartbeat": 13,
      "sim_sec": 65.0,
      "batch_sec": 65.0,
      "filled_units": 40,
      "input_L": 20,
      "filled_L": 20,
      "reactor_L": 0.0,
      "holding_L": 0.0,
      "waste_L": 0.0,
      "mass_error_L": 0.0,
      "energy_kWh": 0.3,
      "temp_C": 22.0,
      "rpm": 0.0,
      "fault_active": 0,
      "fault_latched": 0,
      "recipe_locked": true,
      "batch_complete": true,
      "permit": false,
      "ack": false
    }
  ],
  "context": null
};
