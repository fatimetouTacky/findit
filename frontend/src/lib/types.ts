// Temporary copy of section 4.6. Replace with `npm run gen:api` once openapi.yaml exists.
import type { Category, LocationId } from "./constants";

export interface Post {
  id: string; user_id: string; type: "lost" | "found"; category: Category; subcategory: string;
  title: string; description: string; attributes_json: Record<string, string | null>;
  location_id: LocationId; landmark: string | null; event_date: string;
  image_url_public: string | null; is_masked: boolean; ai_summary: string | null;
  status: "waiting" | "matched" | "pending_verification" | "resolved";
  created_at: string; updated_at: string;
}
export interface List<T> { data: T[]; page: number; limit: number; total: number }
