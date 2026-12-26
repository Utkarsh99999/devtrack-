import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { BehaviorSubject, map, Observable, tap } from 'rxjs';

import { environment } from '../../../environments/environment';
import { AuthService } from './auth.service';
import {
  ApiResponse,
  DashboardSummary,
  NotificationItem,
  Organization,
  OrgMember,
  Project,
  ProjectReportRow,
  TaskAttachment,
  TaskComment,
  TaskItem,
} from '../models/api.models';

@Injectable({ providedIn: 'root' })
export class WorkspaceService {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(AuthService);
  private readonly activeOrgSubject = new BehaviorSubject<Organization | null>(null);

  readonly activeOrg$ = this.activeOrgSubject.asObservable();

  constructor() {
    this.auth.currentUser$.subscribe((user) => {
      if (!user) {
        this.activeOrgSubject.next(null);
      }
    });
  }

  get activeOrg(): Organization | null {
    return this.activeOrgSubject.value;
  }

  setActiveOrg(org: Organization | null): void {
    this.activeOrgSubject.next(org);
  }

  // Organizations
  listOrganizations(): Observable<Organization[]> {
    return this.http
      .get<ApiResponse<Organization[]>>(`${environment.apiV1Url}/organizations`)
      .pipe(
        map((res) => res.data),
        tap((orgs) => {
          if (orgs.length > 0 && !this.activeOrg) {
            this.activeOrgSubject.next(orgs[0]);
          }
        })
      );
  }

  createOrganization(payload: { name: string; description?: string }): Observable<Organization> {
    return this.http
      .post<ApiResponse<Organization>>(`${environment.apiV1Url}/organizations`, payload)
      .pipe(
        map((res) => res.data),
        tap((org) => this.activeOrgSubject.next(org))
      );
  }

  listOrgMembers(orgId: string): Observable<OrgMember[]> {
    return this.http
      .get<ApiResponse<OrgMember[]>>(`${environment.apiV1Url}/organizations/${orgId}/members`)
      .pipe(map((res) => res.data));
  }

  inviteMember(orgId: string, payload: { email: string; role: string }): Observable<{ debug_invite_token?: string }> {
    return this.http
      .post<ApiResponse<{ debug_invite_token?: string }>>(
        `${environment.apiV1Url}/organizations/${orgId}/invitations`,
        payload
      )
      .pipe(map((res) => res.data));
  }

  removeOrgMember(orgId: string, memberUserId: string): Observable<unknown> {
    return this.http.delete(
      `${environment.apiV1Url}/organizations/${orgId}/members/${memberUserId}`
    );
  }

  // Dashboard
  getDashboard(orgId: string): Observable<DashboardSummary> {
    return this.http
      .get<ApiResponse<DashboardSummary>>(`${environment.apiV1Url}/organizations/${orgId}/dashboard`)
      .pipe(map((res) => res.data));
  }

  // Projects
  listProjects(orgId: string): Observable<Project[]> {
    return this.http
      .get<ApiResponse<Project[]>>(`${environment.apiV1Url}/organizations/${orgId}/projects`)
      .pipe(map((res) => res.data));
  }

  createProject(orgId: string, payload: { key: string; name: string; description?: string }): Observable<Project> {
    return this.http
      .post<ApiResponse<Project>>(`${environment.apiV1Url}/organizations/${orgId}/projects`, payload)
      .pipe(map((res) => res.data));
  }

  getProject(projectId: string): Observable<Project> {
    return this.http
      .get<ApiResponse<Project>>(`${environment.apiV1Url}/projects/${projectId}`)
      .pipe(map((res) => res.data));
  }

  deleteProject(projectId: string, force = true): Observable<unknown> {
    return this.http.delete(
      `${environment.apiV1Url}/projects/${projectId}?force=${force ? 'true' : 'false'}`
    );
  }

  // Tasks
  listTasks(projectId: string): Observable<TaskItem[]> {
    return this.http
      .get<ApiResponse<TaskItem[]>>(`${environment.apiV1Url}/projects/${projectId}/tasks?page_size=100`)
      .pipe(map((res) => res.data));
  }

  createTask(
    projectId: string,
    payload: { title: string; description?: string; priority: string; status: string; labels?: string[] }
  ): Observable<TaskItem> {
    return this.http
      .post<ApiResponse<TaskItem>>(`${environment.apiV1Url}/projects/${projectId}/tasks`, payload)
      .pipe(map((res) => res.data));
  }

  getTask(taskId: string): Observable<TaskItem> {
    return this.http
      .get<ApiResponse<TaskItem>>(`${environment.apiV1Url}/tasks/${taskId}`)
      .pipe(map((res) => res.data));
  }

  updateTask(taskId: string, payload: Partial<Pick<TaskItem, 'title' | 'description' | 'status' | 'priority'>>): Observable<TaskItem> {
    return this.http
      .patch<ApiResponse<TaskItem>>(`${environment.apiV1Url}/tasks/${taskId}`, payload)
      .pipe(map((res) => res.data));
  }

  deleteTask(taskId: string): Observable<unknown> {
    return this.http.delete(`${environment.apiV1Url}/tasks/${taskId}`);
  }

  // Comments
  listComments(taskId: string): Observable<TaskComment[]> {
    return this.http
      .get<ApiResponse<TaskComment[]>>(`${environment.apiV1Url}/tasks/${taskId}/comments`)
      .pipe(map((res) => res.data));
  }

  addComment(taskId: string, body: string): Observable<TaskComment> {
    return this.http
      .post<ApiResponse<TaskComment>>(`${environment.apiV1Url}/tasks/${taskId}/comments`, { body })
      .pipe(map((res) => res.data));
  }

  deleteComment(commentId: string): Observable<unknown> {
    return this.http.delete(`${environment.apiV1Url}/comments/${commentId}`);
  }

  // Attachments
  listAttachments(taskId: string): Observable<TaskAttachment[]> {
    return this.http
      .get<ApiResponse<TaskAttachment[]>>(`${environment.apiV1Url}/tasks/${taskId}/attachments`)
      .pipe(map((res) => res.data));
  }

  uploadAttachment(taskId: string, file: File): Observable<TaskAttachment> {
    const formData = new FormData();
    formData.append('file', file);
    return this.http
      .post<ApiResponse<TaskAttachment>>(`${environment.apiV1Url}/tasks/${taskId}/attachments`, formData)
      .pipe(map((res) => res.data));
  }

  deleteAttachment(attachmentId: string): Observable<unknown> {
    return this.http.delete(`${environment.apiV1Url}/attachments/${attachmentId}`);
  }

  // Notifications
  listNotifications(): Observable<{ items: NotificationItem[]; unread: number }> {
    return this.http
      .get<ApiResponse<NotificationItem[]>>(`${environment.apiV1Url}/notifications`)
      .pipe(
        map((res) => ({
          items: res.data,
          unread: Number(res.meta['unread_count'] ?? 0),
        }))
      );
  }

  markNotificationRead(id: string): Observable<unknown> {
    return this.http.post(`${environment.apiV1Url}/notifications/${id}/read`, {});
  }

  markAllNotificationsRead(): Observable<unknown> {
    return this.http.post(`${environment.apiV1Url}/notifications/read-all`, {});
  }

  // Reports
  getProjectReport(orgId: string): Observable<ProjectReportRow[]> {
    return this.http
      .get<ApiResponse<ProjectReportRow[]>>(`${environment.apiV1Url}/reports/organizations/${orgId}/projects`)
      .pipe(map((res) => res.data));
  }

  downloadTasksCsv(orgId: string): Observable<Blob> {
    return this.http.get(`${environment.apiV1Url}/reports/organizations/${orgId}/tasks/export-csv`, {
      responseType: 'blob',
    });
  }
}
