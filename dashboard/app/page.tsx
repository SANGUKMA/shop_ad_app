"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  fetchStats,
  fetchTasks,
  fetchScheduleJobs,
  type DashboardStats,
  type TaskLog,
  type ScheduleJob,
} from "@/lib/api";

const STATUS_LABELS: Record<string, string> = {
  draft: "초안",
  generating: "생성 중",
  reviewing: "검수 대기",
  approved: "승인",
  rejected: "반려",
  publishing: "게시 중",
  published: "게시 완료",
};

const PLATFORM_LABELS: Record<string, string> = {
  naver_blog: "네이버 블로그",
  instagram: "인스타그램",
  youtube: "유튜브",
};

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [tasks, setTasks] = useState<TaskLog[]>([]);
  const [jobs, setJobs] = useState<ScheduleJob[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([fetchStats(), fetchTasks(10), fetchScheduleJobs()])
      .then(([s, t, j]) => {
        setStats(s);
        setTasks(t);
        setJobs(j);
      })
      .catch((e) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold">대시보드</h1>
        <Card>
          <CardContent className="pt-6">
            <p className="text-destructive">백엔드 연결 실패: {error}</p>
            <p className="text-sm text-muted-foreground mt-2">
              uvicorn src.main:app --reload 으로 백엔드를 실행해주세요.
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-bold">대시보드</h1>

      {/* 통계 카드 */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">
              총 콘텐츠
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{stats?.total_contents ?? "-"}</p>
          </CardContent>
        </Card>

        {["reviewing", "approved", "published"].map((status) => (
          <Card key={status}>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {STATUS_LABELS[status]}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-3xl font-bold">
                {stats?.by_status?.[status] ?? 0}
              </p>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* 플랫폼별 현황 */}
      <Card>
        <CardHeader>
          <CardTitle>플랫폼별 콘텐츠</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-3 gap-4">
            {Object.entries(PLATFORM_LABELS).map(([key, label]) => (
              <div
                key={key}
                className="flex items-center justify-between p-3 rounded-lg bg-muted"
              >
                <span className="text-sm font-medium">{label}</span>
                <span className="text-xl font-bold">
                  {stats?.by_platform?.[key] ?? 0}
                </span>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* 최근 작업 */}
        <Card>
          <CardHeader>
            <CardTitle>최근 작업</CardTitle>
          </CardHeader>
          <CardContent>
            {tasks.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                아직 작업 이력이 없습니다.
              </p>
            ) : (
              <div className="space-y-3">
                {tasks.map((task) => (
                  <div
                    key={task.id}
                    className="flex items-center justify-between text-sm"
                  >
                    <div className="flex items-center gap-2">
                      <Badge
                        variant={
                          task.status === "success"
                            ? "default"
                            : task.status === "failed"
                              ? "destructive"
                              : "secondary"
                        }
                      >
                        {task.status}
                      </Badge>
                      <span className="text-muted-foreground">
                        {task.agent}
                      </span>
                    </div>
                    <span className="text-xs text-muted-foreground">
                      {task.started_at
                        ? new Date(task.started_at).toLocaleString("ko-KR")
                        : ""}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* 스케줄 잡 */}
        <Card>
          <CardHeader>
            <CardTitle>활성 스케줄</CardTitle>
          </CardHeader>
          <CardContent>
            {jobs.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                등록된 스케줄이 없습니다.
              </p>
            ) : (
              <div className="space-y-3">
                {jobs.map((job) => (
                  <div
                    key={job.id}
                    className="flex items-center justify-between text-sm"
                  >
                    <span className="font-medium">{job.id}</span>
                    <span className="text-xs text-muted-foreground">
                      다음 실행:{" "}
                      {job.next_run
                        ? new Date(job.next_run).toLocaleString("ko-KR")
                        : "-"}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
