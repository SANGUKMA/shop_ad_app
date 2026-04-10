"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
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
import { Label } from "@/components/ui/label";
import { fetchContents, generateContent, type Content } from "@/lib/api";

const STATUS_LABELS: Record<string, string> = {
  draft: "초안",
  generating: "생성 중",
  reviewing: "검수 대기",
  approved: "승인",
  rejected: "반려",
  publishing: "게시 중",
  published: "게시 완료",
};

const STATUS_VARIANTS: Record<
  string,
  "default" | "secondary" | "destructive" | "outline"
> = {
  draft: "secondary",
  generating: "outline",
  reviewing: "default",
  approved: "default",
  rejected: "destructive",
  publishing: "outline",
  published: "default",
};

const PLATFORM_LABELS: Record<string, string> = {
  naver_blog: "네이버 블로그",
  instagram: "인스타그램",
  youtube: "유튜브",
};

const CONTENT_TYPES = ["시술후기", "뷰티팁", "이벤트공지", "샵소개"];

export default function ContentsPage() {
  const [contents, setContents] = useState<Content[]>([]);
  const [filterPlatform, setFilterPlatform] = useState<string>("all");
  const [filterStatus, setFilterStatus] = useState<string>("all");
  const [generating, setGenerating] = useState(false);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [genPlatform, setGenPlatform] = useState("naver_blog");
  const [genType, setGenType] = useState("시술후기");

  const loadContents = () => {
    const params: { platform?: string; status?: string } = {};
    if (filterPlatform !== "all") params.platform = filterPlatform;
    if (filterStatus !== "all") params.status = filterStatus;
    fetchContents(params).then(setContents).catch(console.error);
  };

  useEffect(() => {
    loadContents();
  }, [filterPlatform, filterStatus]);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      await generateContent({
        platform: genPlatform,
        content_type: genType,
      });
      setDialogOpen(false);
      loadContents();
    } catch (e) {
      console.error(e);
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">콘텐츠 관리</h1>
        <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
          <DialogTrigger render={<Button />}>
              콘텐츠 생성
            </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>새 콘텐츠 생성</DialogTitle>
            </DialogHeader>
            <div className="space-y-4 pt-4">
              <div className="space-y-2">
                <Label>플랫폼</Label>
                <Select value={genPlatform} onValueChange={(v) => v && setGenPlatform(v)}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {Object.entries(PLATFORM_LABELS).map(([k, v]) => (
                      <SelectItem key={k} value={k}>
                        {v}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>콘텐츠 유형</Label>
                <Select value={genType} onValueChange={(v) => v && setGenType(v)}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {CONTENT_TYPES.map((t) => (
                      <SelectItem key={t} value={t}>
                        {t}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <Button
                className="w-full"
                onClick={handleGenerate}
                disabled={generating}
              >
                {generating ? "생성 중..." : "생성 시작"}
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      {/* 필터 */}
      <div className="flex gap-4">
        <Select value={filterPlatform} onValueChange={(v) => v && setFilterPlatform(v)}>
          <SelectTrigger className="w-48">
            <SelectValue placeholder="플랫폼 필터" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">전체 플랫폼</SelectItem>
            {Object.entries(PLATFORM_LABELS).map(([k, v]) => (
              <SelectItem key={k} value={k}>
                {v}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={filterStatus} onValueChange={(v) => v && setFilterStatus(v)}>
          <SelectTrigger className="w-48">
            <SelectValue placeholder="상태 필터" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">전체 상태</SelectItem>
            {Object.entries(STATUS_LABELS).map(([k, v]) => (
              <SelectItem key={k} value={k}>
                {v}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* 콘텐츠 목록 */}
      {contents.length === 0 ? (
        <Card>
          <CardContent className="pt-6">
            <p className="text-center text-muted-foreground">
              콘텐츠가 없습니다. 위의 &quot;콘텐츠 생성&quot; 버튼으로 시작하세요.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {contents.map((content) => (
            <Link key={content.id} href={`/contents/${content.id}`}>
              <Card className="hover:bg-accent/50 transition-colors cursor-pointer">
                <CardContent className="flex items-center justify-between py-4">
                  <div className="flex items-center gap-4">
                    <Badge variant={STATUS_VARIANTS[content.status] ?? "secondary"}>
                      {STATUS_LABELS[content.status] ?? content.status}
                    </Badge>
                    <div>
                      <p className="font-medium">
                        {content.title || "(제목 없음)"}
                      </p>
                      <p className="text-sm text-muted-foreground">
                        {PLATFORM_LABELS[content.platform] ?? content.platform}{" "}
                        / {content.content_type}
                      </p>
                    </div>
                  </div>
                  <span className="text-xs text-muted-foreground">
                    {content.created_at
                      ? new Date(content.created_at).toLocaleString("ko-KR")
                      : ""}
                  </span>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
