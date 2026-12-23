// What the things you carry are called. One table for finds, shops, saves and the admin terminal, so that a name can never differ.
export const ITEM_NAMES = {
  lighter: 'Lighter', flashlight: 'Torch', vitamins: 'Night coffee', lockpick: 'Pass key', crucifix: 'Do Not Disturb sign', key: 'Room key', receipt: 'Paid receipt',
};
export const itemName = (id, otherwise = 'Item') => (Object.hasOwn(ITEM_NAMES, id) ? ITEM_NAMES[id] : otherwise);
