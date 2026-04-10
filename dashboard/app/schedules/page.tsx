"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  fetchSchedules,
  fetchScheduleJobs,
  createSchedule,
  updateSchedule,
  deleteSchedule,
  type Schedule,
  type ScheduleJob,
} from "@/lib/api";

const PLATFORM_LABELS: Record<string, string> = {
  naver_blog: "네이버 블로그",
  instagram: "인스타그램",
  youtube: "유튜브",
};

const CONTENT_TYPES = ["시술후기", "뷰티팁", "이벤트공지", "샵소개"];

export default function SchedulesPage() {
  const [schedules, setSchedules] = useState<Schedule[]>([]);
  const [jobs, setJobs] = useState<ScheduleJob[]>([]);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [newPlatform, setNewPlatform] = useState("naver_blog");
  const [newType, setNewType] = useState("시술후기");
  const [newCron, setNewCron] = useState("0 10 * * 1,3,5");

  const load = () => {
    fetchSchedules().then(setSchedules).catch(console.error);
    fetchScheduleJobs().then(setJobs).catch(console.error);
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async () => {
    await createSchedule({
      platform: newPlatform,
      content_type: newType,
      cron_expression: newCron,
    });
    setDialogOpen(false);
    load();
  };

  const handleToggle = async (schedule: Schedule) => {
    await updateSchedule(schedule.id, { is_active: !schedule.is_active });
    load();
  };

  const handleDelete = async (id: string) => {
    await deleteSchedule(id);
    load();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">스케줄 관리</h1>
        <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
          <DialogTrigger render={<Button />}>
              스케줄 추가
            </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>새 스케줄 추가</DialogTitle>
            </DialogHeader>
            <div className="space-y-4 pt-4">
              <div className="space-y-2">
                <Label>플랫폼</Label>
                <Select value={newPlatform} onValueChange={(v) => v && setNewPlatform(v)}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {Object.entries(PLATFORM_LABELS).map(([k, v]) => (
                      <SelectItem key={k} value={k}>{v}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>콘텐츠 유형</Label>
                <Select value={newType} onValueChange={(v) => v && setNewType(v)}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {CONTENT_TYPES.map((t) => (
                      <SelectItem key={t} value={t}>{t}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Cron 표현식</Label>
                <Input
                  value={newCron}
                  onChange={(e) => setNewCron(e.target.value)}
                  placeholder="0 10 * * 1,3,5"
                />
                <p className="text-xs text-muted-foreground">
                  예: 0 10 * * 1,3,5 = 매주 월/수/금 10:00
                </p>
              </div>
              <Button className="w-full" onClick={handleCreate}>
                추가
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      {/* DB 스케줄 목록 */}
      <Card>
        <CardHeader>
          <CardTitle>등록된 스케줄</CardTitle>
        </CardHeader>
        <CardContent>
          {schedules.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              등록된 스케줄이 없습니다.
            </p>
          ) : (
            <div className="space-y-4">
              {schedules.map((s) => (
                <div
                  key={s.id}
                  className="flex items-center justify-between p-4 rounded-lg border"
                >
                  <div className="flex items-center gap-4">
                    <Switch
                      checked={s.is_active}
                      onCheckedChange={() => handleToggle(s)}
                    />
                    <div>
                      <p className="font-medium">
                        {PLATFORM_LABELS[s.platform] ?? s.platform} /{" "}
                        {s.content_type}
                      </p>
                      <p className="text-sm text-muted-foreground font-mono">
                        {s.cron_expression}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <Badge variant={s.is_active ? "default" : "secondary"}>
                      {s.is_active ? "활성" : "비활성"}
                    </Badge>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-destructive"
                      onClick={() => handleDelete(s.id)}
                    >
                      삭제
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* APScheduler 활성 잡 */}
      <Card>
        <CardHeader>
          <CardTitle>APScheduler 활성 잡</CardTitle>
        </CardHeader>
        <CardContent>
          {jobs.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              활성 잡이 없습니다.
            </p>
          ) : (
            <div className="space-y-3">
              {jobs.map((job) => (
                <div
                  key={job.id}
                  className="flex items-center justify-between p-3 rounded-lg bg-muted"
                >
                  <div>
                    <p className="font-medium text-sm">{job.id}</p>
                    <p className="text-xs text-muted-foreground font-mono">
                      {job.trigger}
                    </p>
                  </div>
                  <span className="text-xs text-muted-foreground">
                    다음:{" "}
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
  );
}
