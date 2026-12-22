import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { ApiResponse, AppInfo, ReadinessStatus } from '../models/api.models';

@Injectable({
  providedIn: 'root',
})
export class SystemHealthService {
  private readonly http = inject(HttpClient);

  getAppInfo(): Observable<AppInfo> {
    return this.http
      .get<ApiResponse<AppInfo>>(`${environment.apiV1Url}/info`)
      .pipe(map((response) => response.data));
  }

  getReadiness(): Observable<ReadinessStatus> {
    return this.http.get<ReadinessStatus>(`${environment.apiBaseUrl}/health/ready`);
  }
}
