import axios from "axios";

export const AUTH_TOKEN_KEY = "ransomshield_access_token";

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000",
  timeout: 10000,
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(AUTH_TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export type UserRole = "admin" | "security_officer" | "employee";

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
}

export interface Organisation {
  id: number;
  name: string;
  industry: string | null;
  size_band: string | null;
}

export interface User {
  id: number;
  organisation_id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
  organisation: Organisation;
}

export interface AuthMeResponse {
  user: User;
  organisation: Organisation;
}

export interface RegisterOrgPayload {
  organisation_name: string;
  industry?: string;
  size_band?: string;
  full_name: string;
  email: string;
  password: string;
}

export interface LoginPayload {
  email: string;
  password: string;
  role?: UserRole;
}

export interface CreateUserPayload {
  full_name: string;
  email: string;
  role: UserRole;
  temporary_password?: string;
}

export interface CreateUserResponse {
  user: User;
  temporary_password: string;
}

export interface UserListResponse {
  users: User[];
}

export type AssessmentType = "organisation" | "awareness";
export type OrgAnswerValue = "yes" | "partial" | "no" | "not_sure";
export type AwarenessAnswerValue = "correct" | "wrong";
export type AnswerValue = OrgAnswerValue | AwarenessAnswerValue;

export interface Question {
  id: number;
  category: string;
  question_type: AssessmentType;
  prompt: string;
  help_text: string | null;
  order_index: number;
  is_active: boolean;
}

export interface Assessment {
  id: number;
  organisation_id: number;
  created_by_user_id: number | null;
  title: string;
  assessment_type: AssessmentType;
  status: string;
  overall_score: number | null;
  overall_risk_level: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface Answer {
  id: number;
  assessment_id: number;
  question_id: number;
  user_id: number;
  answer_value: AnswerValue;
  notes: string | null;
  updated_at: string;
}

export interface AssessmentDetailResponse {
  assessment: Assessment;
  questions: Question[];
  my_answers: Answer[];
}

export interface AnswerSubmissionItem {
  question_id: number;
  answer_value: AnswerValue;
  notes?: string;
}

export interface SubmitAnswersResponse {
  assessment: Assessment;
  submitted_count: number;
  answers: Answer[];
}

export type RiskLevel = "Low" | "Medium" | "High" | "Critical";

export interface CategoryRisk {
  id: number;
  category: string;
  category_label: string;
  impact: number;
  likelihood: number;
  score: number;
  risk_level: RiskLevel;
  weak_count: number;
  total_count: number;
  explanation: string;
  calculated_at: string;
}

export interface RiskReportResponse {
  assessment_id: number;
  assessment_title: string;
  assessment_type: string;
  status: string;
  overall_score: number;
  overall_risk_level: RiskLevel;
  overall_explanation: string;
  formula_note: string;
  prototype_disclaimer: string;
  categories: CategoryRisk[];
}

export interface AssessmentRiskSummaryItem {
  assessment_id: number;
  title: string;
  assessment_type: string;
  status: string;
  overall_score: number | null;
  overall_risk_level: RiskLevel | null;
  created_at: string;
  completed_at: string | null;
}

export type PriorityLevel = "low" | "medium" | "high" | "critical";
export type RecommendationStatus = "open" | "in_progress" | "completed";

export interface Recommendation {
  id: number;
  organisation_id: number;
  assessment_id: number | null;
  category: string;
  priority: PriorityLevel;
  title: string;
  description: string;
  owner: string | null;
  status: RecommendationStatus;
  due_date: string | null;
  created_at: string;
  updated_at: string;
}

export interface GenerateRecommendationsResponse {
  assessment_id: number;
  generated_count: number;
  recommendations: Recommendation[];
}

export interface UpdateRecommendationPayload {
  owner?: string | null;
  status?: RecommendationStatus;
  due_date?: string | null;
  priority?: PriorityLevel;
}

export type IncidentStatus = "open" | "contained" | "recovering" | "resolved";

export interface Incident {
  id: number;
  organisation_id: number;
  reported_by_user_id: number | null;
  title: string;
  description: string;
  severity: PriorityLevel;
  status: IncidentStatus;
  detected_at: string | null;
  resolved_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface CreateIncidentPayload {
  title: string;
  description: string;
  severity: PriorityLevel;
}

export interface UpdateIncidentPayload {
  title?: string;
  description?: string;
  severity?: PriorityLevel;
  status?: IncidentStatus;
}

export interface DashboardSummary {
  role: UserRole;
  organisation_name: string;
  overall_risk_score: number | null;
  overall_risk_level: RiskLevel | null;
  latest_scored_assessment_title: string | null;
  org_assessments_total: number;
  org_assessments_completed: number;
  awareness_assessments_total: number;
  awareness_questions_total: number;
  my_awareness_answered_count: number;
  open_recommendations: number;
  in_progress_recommendations: number;
  completed_recommendations: number;
  open_incidents: number;
  active_incidents: number;
  resolved_incidents: number;
  total_users: number | null;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>("/api/health");
  return data;
}

export async function registerOrg(
  payload: RegisterOrgPayload
): Promise<AuthResponse> {
  const { data } = await apiClient.post<AuthResponse>(
    "/api/auth/register",
    payload
  );
  return data;
}

export async function loginUser(payload: LoginPayload): Promise<AuthResponse> {
  const { data } = await apiClient.post<AuthResponse>(
    "/api/auth/login",
    payload
  );
  return data;
}

export async function fetchMe(): Promise<AuthMeResponse> {
  const { data } = await apiClient.get<AuthMeResponse>("/api/auth/me");
  return data;
}

export async function fetchUsers(): Promise<User[]> {
  const { data } = await apiClient.get<UserListResponse>("/api/users");
  return data.users;
}

export async function createUser(
  payload: CreateUserPayload
): Promise<CreateUserResponse> {
  const { data } = await apiClient.post<CreateUserResponse>(
    "/api/users",
    payload
  );
  return data;
}

export async function deactivateUser(userId: number): Promise<User> {
  const { data } = await apiClient.patch<User>(
    `/api/users/${userId}/deactivate`
  );
  return data;
}

export async function fetchAssessments(
  assessmentType?: AssessmentType
): Promise<Assessment[]> {
  const { data } = await apiClient.get<{ assessments: Assessment[] }>(
    "/api/assessments",
    {
      params: assessmentType ? { assessment_type: assessmentType } : undefined,
    }
  );
  return data.assessments;
}

export async function createAssessment(payload: {
  title: string;
  assessment_type: AssessmentType;
}): Promise<Assessment> {
  const { data } = await apiClient.post<Assessment>("/api/assessments", payload);
  return data;
}

export async function fetchAssessmentDetail(
  assessmentId: number
): Promise<AssessmentDetailResponse> {
  const { data } = await apiClient.get<AssessmentDetailResponse>(
    `/api/assessments/${assessmentId}`
  );
  return data;
}

export async function submitAssessmentAnswers(
  assessmentId: number,
  answers: AnswerSubmissionItem[]
): Promise<SubmitAnswersResponse> {
  const { data } = await apiClient.post<SubmitAnswersResponse>(
    `/api/assessments/${assessmentId}/submit`,
    { answers }
  );
  return data;
}

export async function fetchRiskSummary(): Promise<AssessmentRiskSummaryItem[]> {
  const { data } = await apiClient.get<{
    assessments: AssessmentRiskSummaryItem[];
  }>("/api/risk/summary");
  return data.assessments;
}

export async function calculateAssessmentRisk(
  assessmentId: number
): Promise<RiskReportResponse> {
  const { data } = await apiClient.post<RiskReportResponse>(
    `/api/risk/assessments/${assessmentId}/calculate`
  );
  return data;
}

export async function fetchAssessmentRiskReport(
  assessmentId: number
): Promise<RiskReportResponse> {
  const { data } = await apiClient.get<RiskReportResponse>(
    `/api/risk/assessments/${assessmentId}`
  );
  return data;
}

export async function generateRecommendations(
  assessmentId: number
): Promise<GenerateRecommendationsResponse> {
  const { data } = await apiClient.post<GenerateRecommendationsResponse>(
    `/api/recommendations/assessments/${assessmentId}/generate`
  );
  return data;
}

export async function fetchRecommendations(filters?: {
  assessment_id?: number;
  status?: RecommendationStatus;
  priority?: PriorityLevel;
}): Promise<Recommendation[]> {
  const { data } = await apiClient.get<{ recommendations: Recommendation[] }>(
    "/api/recommendations",
    { params: filters }
  );
  return data.recommendations;
}

export async function updateRecommendation(
  recommendationId: number,
  payload: UpdateRecommendationPayload
): Promise<Recommendation> {
  const { data } = await apiClient.patch<Recommendation>(
    `/api/recommendations/${recommendationId}`,
    payload
  );
  return data;
}

export async function fetchIncidents(filters?: {
  status?: IncidentStatus;
  severity?: PriorityLevel;
}): Promise<Incident[]> {
  const { data } = await apiClient.get<{ incidents: Incident[] }>(
    "/api/incidents",
    { params: filters }
  );
  return data.incidents;
}

export async function fetchIncident(incidentId: number): Promise<Incident> {
  const { data } = await apiClient.get<Incident>(
    `/api/incidents/${incidentId}`
  );
  return data;
}

export async function createIncident(
  payload: CreateIncidentPayload
): Promise<Incident> {
  const { data } = await apiClient.post<Incident>("/api/incidents", payload);
  return data;
}

export async function updateIncident(
  incidentId: number,
  payload: UpdateIncidentPayload
): Promise<Incident> {
  const { data } = await apiClient.patch<Incident>(
    `/api/incidents/${incidentId}`,
    payload
  );
  return data;
}

export async function fetchDashboardSummary(): Promise<DashboardSummary> {
  const { data } = await apiClient.get<DashboardSummary>(
    "/api/dashboard/summary"
  );
  return data;
}

export function extractApiError(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string" && detail.trim()) {
      return detail;
    }
    if (Array.isArray(detail) && detail.length > 0 && detail[0]?.msg) {
      return String(detail[0].msg);
    }
  }
  return fallback;
}
