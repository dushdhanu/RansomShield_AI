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
