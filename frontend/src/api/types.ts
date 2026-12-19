// Mirrors the backend's response shapes (backend/app/api_models.py and schemas.py).

export type Role = "technician" | "supervisor" | "head";
export type CardType = "fix" | "setup" | "tuning";

export interface User {
  id: string;
  name: string;
  role: Role;
  is_expert: boolean;
  leaving_date: string | null;
}

export interface Machine {
  id: string;
  name: string;
  model: string;
  location: string;
  card_count: number;
}

export interface Step {
  text: string;
  text_en: string;
  key_point: string;
  reason: string;
  quote: string;
  audio_start: number | null;
  warning: string;
  tool: string;
  minutes: number | null;
}

export interface Part {
  name: string;
  part_number: string;
  qty: string;
}

export interface Setting {
  name: string;
  from_value: string;
  to_value: string;
  undo_when: string;
}

export interface CardBody {
  type: CardType;
  title: string;
  title_en: string;
  language: string;
  problem: string;
  cause: string;
  safety: string[];
  no_hazard_note: string;
  steps: Step[];
  checks: string[];
  settings: Setting[];
  part_number: string;
  symptoms: string[];
  tools: string[];
  parts: Part[];
  ppe: string[];
  time_minutes: number | null;
  skill: string;
  if_not_fixed: string;
}

export interface Card {
  id: string;
  machine_id: string;
  type: CardType;
  status: "draft" | "verified";
  language: string;
  expert_id: string;
  created_at: string;
  expert_name: string;
  verified_by_name: string | null;
  verified_at: string | null;
  worked: number;
  uses: number;
  has_sample_feedback: boolean;
  body: CardBody;
}

export type RiskLevel = "red" | "amber" | "green" | "gap";

export interface Risk {
  machine_id: string;
  machine_name: string;
  level: RiskLevel;
  card_count: number;
  experts: string[];
  earliest_leaving: string | null;
}

export interface Turn {
  who: "ai" | "expert";
  text: string;
}

export interface Session {
  id: string;
  machine_id: string;
  card_type: CardType;
  status: "awaiting_answer" | "processing" | "done" | "failed";
  language: string;
  complete: boolean;
  turns: Turn[];
  question: string | null;
  error: string | null;
  card_id: string | null;
  progress_done: number;
  progress_total: number;
  photo_count: number;
  problem: string;
  fix: string;
  asking_about: string | null;
  checklist: { key: string; done: boolean }[];
}

export interface CardPhoto {
  key: string;
  url: string;
  step: number | null;
}
export interface Media {
  sources: { text: string; url: string }[];
  photos: CardPhoto[];
}
