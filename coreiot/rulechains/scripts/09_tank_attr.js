// F04 / T12 – Script transform "tankEmpty attribute": stored on the Tenant (via "change originator"
// -> Tenant, then "save attributes") so the Pot branch can read it with "tenant attributes".
return {msg: {tankEmpty: msg.tank_empty == true}, metadata: metadata, msgType: 'POST_ATTRIBUTES_REQUEST'};
