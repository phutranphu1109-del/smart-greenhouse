// F04 / T12 – Script transform "Pump ON RPC". The "rpc call request" node sends
// {method, params} to the originator (Pot A/B); the gateway receives it on v1/gateway/rpc
// and maps setPump(true) -> cmnd/greenhouse/Power1 ON.
return {msg: {method: 'setPump', params: true}, metadata: metadata, msgType: msgType};
