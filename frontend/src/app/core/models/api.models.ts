export interface ApiResponse<T> {
  success: boolean;
  data: T;
  meta: Record<string, unknown>;
}

export interface ErrorDetail {
  code: string;
  message: string;
  details: unknown;
  request_id: string | null;
}

export interface ErrorResponse {
  success: false;
  error: ErrorDetail;
}

export interface AppInfo {
  name: string;
  version: string;
  environment: string;
  api_prefix: string;
  phase: string;
  request_id: string | null;
}

export interface ReadinessStatus {
  status: 'ready' | 'degraded';
  checks: Record<string, string>;
  request_id: string | null;
}

export interface UserSummary {
  id: string;
  email: string;
  full_name: string;
  avatar_url: string | null;
  bio: string | null;
  system_role: string;
  is_active: boolean;
  created_at: string;
}

export interface AuthTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserSummary;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  owner_id: string;
  my_role: string | null;
  created_at: string;
  updated_at: string;
}

export interface OrgMember {
  user_id: string;
  email: string;
  full_name: string;
  role: string;
  joined_at: string;
}

export interface Project {
  id: string;
  organization_id: string;
  key: string;
  name: string;
  description: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface Label {
  id: string;
  name: string;
  color_hex: string;
}

export interface TaskItem {
  id: string;
  project_id: string;
  organization_id: string;
  issue_number: number;
  issue_key: string;
  title: string;
  description: string | null;
  status: 'backlog' | 'todo' | 'in_progress' | 'in_review' | 'done' | 'cancelled';
  priority: 'low' | 'medium' | 'high' | 'urgent';
  assignee_id: string | null;
  assignee_name: string | null;
  reporter_id: string | null;
  due_date: string | null;
  completed_at: string | null;
  labels: Label[];
  created_at: string;
  updated_at: string;
}

export interface TaskComment {
  id: string;
  task_id: string;
  author_id: string | null;
  author_name: string | null;
  body: string;
  is_edited: boolean;
  created_at: string;
}

export interface TaskAttachment {
  id: string;
  task_id: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  created_at: string;
}

export interface DashboardSummary {
  total_projects: number;
  total_tasks: number;
  pending_tasks: number;
  completed_tasks: number;
  overdue_tasks: number;
  tasks_by_status: Record<string, number>;
  tasks_by_priority: Record<string, number>;
  team_productivity: Array<{ user_id: string; full_name: string; completed_tasks: number }>;
  recent_activity: Array<{
    id: string;
    action: string;
    entity_type: string;
    entity_id: string;
    metadata: Record<string, unknown>;
    created_at: string;
  }>;
}

export interface NotificationItem {
  id: string;
  type: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface ProjectReportRow {
  project_id: string;
  key: string;
  name: string;
  status: string;
  total_tasks: number;
  completed_tasks: number;
  completion_pct: number;
}
