export type LeadTemperature = "hot" | "warm" | "cold";
export type LeadStatus =
  | "new"
  | "qualifying"
  | "qualified"
  | "proposal_sent"
  | "won"
  | "lost";

export type WorkflowStage =
  | "lead_created"
  | "lead_qualified"
  | "followup_drafted"
  | "followup_approved"
  | "consultation_scheduled"
  | "proposal_generated"
  | "deal_won"
  | "deal_lost";

export interface LeadNote {
  id: string;
  lead_id: string;
  staff_id: string | null;
  author_name: string;
  content: string;
  created_at: string;
}

export interface LeadActivity {
  id: string;
  lead_id: string | null;
  actor_type: string;
  action: string;
  details_json: Record<string, unknown>;
  created_at: string;
}

export interface StaffMember {
  id: string;
  email: string;
  full_name: string;
  role: "admin" | "sales" | "viewer";
  is_active: boolean;
}

export interface Lead {
  id: string;
  customer_id: string | null;
  visitor_id: string | null;
  service_type: string;
  budget_inr: number | null;
  budget_text: string | null;
  timeline: string | null;
  requirements_json: Record<string, unknown>;
  lead_score: number;
  temperature: LeadTemperature;
  score_reason: string | null;
  status: LeadStatus;
  workflow_stage?: WorkflowStage;
  assigned_staff_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface Customer {
  id: string;
  full_name: string | null;
  email: string | null;
  phone: string | null;
  company_name: string | null;
  source: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  sender_type: "visitor" | "ai" | "staff" | "system";
  content: string;
  created_at: string;
}

export interface ConversationSummary {
  id: string;
  visitor_id: string | null;
  customer_id: string | null;
  lead_id: string | null;
  channel: string;
  status: "active" | "handed_off" | "closed";
  created_at: string;
  updated_at: string;
  customer?: Customer | null;
  lead?: Lead | null;
  last_message?: string;
  message_count?: number;
}

export interface Appointment {
  id: string;
  lead_id: string | null;
  customer_id: string | null;
  scheduled_at: string;
  duration_mins: number;
  meeting_link: string | null;
  status: "scheduled" | "completed" | "cancelled" | "no_show";
  notes: string | null;
  created_at: string;
}

export interface FollowUp {
  id: string;
  lead_id: string;
  customer_id: string | null;
  channel: string;
  subject: string | null;
  message_body: string;
  status: "draft" | "scheduled" | "sent" | "cancelled";
  sent_at: string | null;
  created_at: string;
}

export interface AnalyticsSummary {
  total_leads: number;
  hot_leads: number;
  warm_leads: number;
  cold_leads: number;
  scheduled_appointments: number;
  average_lead_score: number;
  booking_conversion_rate: number;
  by_service: Record<string, number>;
  by_status: Record<string, number>;
  recent_activities: Array<{
    id: string;
    lead_id: string | null;
    actor_type: string;
    action: string;
    details_json: Record<string, unknown>;
    created_at: string;
  }>;
}

export interface CompanySettings {
  id: string;
  company_name: string;
  tagline: string;
  working_hours_start: string;
  working_hours_end: string;
  slot_duration_mins: number;
  hot_score_threshold: number;
  warm_score_threshold: number;
  auto_send_followups: boolean;
  services_config: Array<{
    service_type: string;
    title: string;
    typical_budget_inr: string;
    typical_timeline_weeks: string;
  }>;
}

export interface ChatMessageResponse {
  conversation_id: string;
  lead_id: string;
  reply: string;
  extracted: {
    service_type: string;
    budget_inr: number | null;
    budget_text: string | null;
    timeline: string | null;
    key_features: string[];
    platform_targets: string[];
    missing_info: string[];
  };
  qualification: {
    score: number;
    temperature: LeadTemperature;
    reasons: string[];
    score_reason: string;
    next_best_action: string;
  };
  offer_booking: boolean;
}

export interface SlotOption {
  scheduled_at: string;
  label: string;
}
