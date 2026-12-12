// F04 / T12 – Script transform "Pump OFF RPC" (after the 5 s delay node).
// The gateway also stops the pump after pump_max_seconds as a safety net.
return {msg: {method: 'setPump', params: false}, metadata: metadata, msgType: msgType};
