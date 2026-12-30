// Contract v2.0, sections 4.1 to 4.3. Do not add or rename values.
export type Locale = "fr" | "ar";
export const POST_TYPES = ["lost", "found"] as const;
export const POST_STATUSES = ["waiting", "matched", "pending_verification", "resolved"] as const;
export const CONTACT_CHANNELS = ["whatsapp", "phone", "in_app"] as const;
export const PROOF_TYPES = ["receipt", "photo", "serial", "secret_mark", "document_ref"] as const;
export const SUBCATEGORIES = {
  objects: ["phone", "wallet", "keys", "bag", "laptop", "watch", "other"],
  documents: ["national_id", "passport", "driver_license", "residence_card", "carte_grise", "diploma", "other"],
  animals: ["cat", "dog", "dromedary", "goat", "sheep", "bird", "other"],
} as const;
export type Category = keyof typeof SUBCATEGORIES;
export const LOCATIONS = {
  "nktt-tevragh-zeina": "Tevragh-Zeina", "nktt-ksar": "Ksar", "nktt-arafat": "Arafat",
  "nktt-dar-naim": "Dar-Naïm", "nktt-teyarett": "Teyarett", "nktt-sebkha": "Sebkha",
  "nktt-el-mina": "El Mina", "nktt-toujounine": "Toujounine", "nktt-riyadh": "Riyadh",
  nouadhibou: "Nouadhibou", rosso: "Rosso", atar: "Atar", kaedi: "Kaédi",
  kiffa: "Kiffa", zouerat: "Zouérat", nema: "Néma",
} as const;
export type LocationId = keyof typeof LOCATIONS;
