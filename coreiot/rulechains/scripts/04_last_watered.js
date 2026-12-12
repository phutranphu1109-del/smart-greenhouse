// F04 / T12 – Script transform "lastWatered = now", then "save attributes" (server scope).
// The 30-min check in 01_is_water_now.js reads this back. metadata.ts = message time in ms, kept as a string
// (a TBEL number would be stored as 1.79E12 and lose digits).
return {msg: {lastWatered: metadata.ts}, metadata: metadata, msgType: 'POST_ATTRIBUTES_REQUEST'};
