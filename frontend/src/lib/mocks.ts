import type { List, Post } from "./types";

export const mockPosts: List<Post> = {
  page: 1, limit: 20, total: 1,
  data: [{
    id: "11111111-1111-4111-8111-111111111111", user_id: "22222222-2222-4222-8222-222222222222",
    type: "lost", category: "objects", subcategory: "phone", title: "Téléphone noir",
    description: "Perdu près du marché.", attributes_json: { item_type: "phone", color: "noir", brand_model: null, serial_masked: null },
    location_id: "nktt-ksar", landmark: null, event_date: "2026-12-30", image_url_public: null,
    is_masked: false, ai_summary: null, status: "waiting",
    created_at: "2026-12-30T14:05:00Z", updated_at: "2026-12-30T14:05:00Z",
  }],
};
