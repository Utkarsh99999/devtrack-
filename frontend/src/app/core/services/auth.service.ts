import { HttpClient } from '@angular/common/http';
import { inject, Injectable, NgZone, OnDestroy } from '@angular/core';
import { Router } from '@angular/router';
import { BehaviorSubject, map, Observable, tap } from 'rxjs';

import { environment } from '../../../environments/environment';
import { ApiResponse, AuthTokenResponse, UserSummary } from '../models/api.models';
import { ConfirmDialogService } from './confirm-dialog.service';
import { ToastService } from './toast.service';

const ACCESS_KEY = 'devtrack_access_token';
const REFRESH_KEY = 'devtrack_refresh_token';
const USER_KEY = 'devtrack_user';
const AUTH_CHANNEL = 'devtrack_auth_sync';

type AuthSyncMessage = { type: 'logout' } | { type: 'login' };

@Injectable({ providedIn: 'root' })
export class AuthService implements OnDestroy {
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);
  private readonly ngZone = inject(NgZone);
  private readonly confirmDialog = inject(ConfirmDialogService);
  private readonly toast = inject(ToastService);

  private readonly userSubject = new BehaviorSubject<UserSummary | null>(this.loadStoredUser());
  private readonly channel: BroadcastChannel | null =
    typeof BroadcastChannel !== 'undefined' ? new BroadcastChannel(AUTH_CHANNEL) : null;

  private readonly onStorage = (event: StorageEvent): void => {
    if (event.storageArea !== localStorage) return;
    if (event.key === null || event.key === ACCESS_KEY) {
      if (!event.newValue) {
        this.handleRemoteLogout();
      } else if (!this.userSubject.value) {
        this.handleRemoteLogin();
      }
    }
  };

  readonly currentUser$ = this.userSubject.asObservable();

  constructor() {
    if (this.channel) {
      this.channel.onmessage = (event: MessageEvent<AuthSyncMessage>) => {
        if (event.data?.type === 'logout') {
          this.handleRemoteLogout();
        } else if (event.data?.type === 'login') {
          this.handleRemoteLogin();
        }
      };
    }

    if (typeof window !== 'undefined') {
      window.addEventListener('storage', this.onStorage);
    }
  }

  ngOnDestroy(): void {
    this.channel?.close();
    if (typeof window !== 'undefined') {
      window.removeEventListener('storage', this.onStorage);
    }
  }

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
        tap((tokens) => this.persistSession(tokens, false))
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
    this.clearSession(true);
  }

  clearSession(broadcast = true): void {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    localStorage.removeItem(USER_KEY);
    this.userSubject.next(null);
    if (broadcast) {
      this.channel?.postMessage({ type: 'logout' } satisfies AuthSyncMessage);
    }
  }

  private persistSession(tokens: AuthTokenResponse, broadcast = true): void {
    localStorage.setItem(ACCESS_KEY, tokens.access_token);
    localStorage.setItem(REFRESH_KEY, tokens.refresh_token);
    localStorage.setItem(USER_KEY, JSON.stringify(tokens.user));
    this.userSubject.next(tokens.user);
    if (broadcast) {
      this.channel?.postMessage({ type: 'login' } satisfies AuthSyncMessage);
    }
  }

  private handleRemoteLogout(): void {
    this.ngZone.run(() => {
      const wasAuthenticated = this.userSubject.value !== null || !this.router.url.startsWith('/auth');
      this.confirmDialog.resolve(false);
      this.userSubject.next(null);

      if (wasAuthenticated && !this.router.url.startsWith('/auth')) {
        this.toast.info('You were signed out in another tab.');
        this.router.navigate(['/auth/login']);
      }
    });
  }

  private handleRemoteLogin(): void {
    this.ngZone.run(() => {
      const user = this.loadStoredUser();
      if (!user) return;
      this.userSubject.next(user);
      if (this.router.url.startsWith('/auth')) {
        this.toast.info('Signed in from another tab.');
        this.router.navigate(['/dashboard']);
      }
    });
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
