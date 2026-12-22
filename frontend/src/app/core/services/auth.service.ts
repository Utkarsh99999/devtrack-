import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { BehaviorSubject, map, Observable, tap } from 'rxjs';

import { environment } from '../../../environments/environment';
import { ApiResponse, AuthTokenResponse, UserSummary } from '../models/api.models';

const ACCESS_KEY = 'devtrack_access_token';
const REFRESH_KEY = 'devtrack_refresh_token';
const USER_KEY = 'devtrack_user';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly userSubject = new BehaviorSubject<UserSummary | null>(this.loadStoredUser());

  readonly currentUser$ = this.userSubject.asObservable();

  get currentUser(): UserSummary | null {
    return this.userSubject.value;
  }

  get accessToken(): string | null {
    return localStorage.getItem(ACCESS_KEY);
  }

  get refreshToken(): string | null {
    return localStorage.getItem(REFRESH_KEY);
  }

  get isAuthenticated(): boolean {
    return Boolean(this.accessToken);
  }

  register(payload: { email: string; password: string; full_name: string }): Observable<AuthTokenResponse> {
    return this.http
      .post<ApiResponse<AuthTokenResponse>>(`${environment.apiV1Url}/auth/register`, payload)
      .pipe(
        map((res) => res.data),
        tap((tokens) => this.persistSession(tokens))
      );
  }

  login(payload: { email: string; password: string }): Observable<AuthTokenResponse> {
    return this.http
      .post<ApiResponse<AuthTokenResponse>>(`${environment.apiV1Url}/auth/login`, payload)
      .pipe(
        map((res) => res.data),
        tap((tokens) => this.persistSession(tokens))
      );
  }

  refresh(): Observable<AuthTokenResponse> {
    const refresh_token = this.refreshToken ?? '';
    return this.http
      .post<ApiResponse<AuthTokenResponse>>(`${environment.apiV1Url}/auth/refresh`, { refresh_token })
      .pipe(
        map((res) => res.data),
        tap((tokens) => this.persistSession(tokens))
      );
  }

  forgotPassword(email: string): Observable<{ message: string; debug_reset_token: string | null }> {
    return this.http
      .post<ApiResponse<{ message: string; debug_reset_token: string | null }>>(
        `${environment.apiV1Url}/auth/forgot-password`,
        { email }
      )
      .pipe(map((res) => res.data));
  }

  updateProfile(payload: { full_name?: string; bio?: string }): Observable<UserSummary> {
    return this.http
      .patch<ApiResponse<UserSummary>>(`${environment.apiV1Url}/users/me`, payload)
      .pipe(
        map((res) => res.data),
        tap((user) => {
          localStorage.setItem(USER_KEY, JSON.stringify(user));
          this.userSubject.next(user);
        })
      );
  }

  logout(): void {
    const refresh_token = this.refreshToken;
    if (refresh_token) {
      this.http.post(`${environment.apiV1Url}/auth/logout`, { refresh_token }).subscribe({
        error: () => undefined,
      });
    }
    this.clearSession();
  }

  clearSession(): void {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    localStorage.removeItem(USER_KEY);
    this.userSubject.next(null);
  }

  private persistSession(tokens: AuthTokenResponse): void {
    localStorage.setItem(ACCESS_KEY, tokens.access_token);
    localStorage.setItem(REFRESH_KEY, tokens.refresh_token);
    localStorage.setItem(USER_KEY, JSON.stringify(tokens.user));
    this.userSubject.next(tokens.user);
  }

  private loadStoredUser(): UserSummary | null {
    const raw = localStorage.getItem(USER_KEY);
    if (!raw) return null;
    try {
      return JSON.parse(raw) as UserSummary;
    } catch {
      return null;
    }
  }
}
