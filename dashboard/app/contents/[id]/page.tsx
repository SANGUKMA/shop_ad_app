"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import {
  fetchContent,
  updateContent,
  approveContent,
  rejectContent,
  publishContent,
  type Content,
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

export default function ContentDetailPage() {
  const params = useParams();
  const router = useRouter();
  const id = params.id as string;

  const [content, setContent] = useState<Content | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [editBody, setEditBody] = useState("");
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [actionLoading, setActionLoading] = useState<string | null>(null);

  useEffect(() => {
    fetchContent(id)
      .then((c) => {
        setContent(c);
        setEditTitle(c.title);
        setEditBody(c.body);
      })
      .catch(console.error);
  }, [id]);

  const handleSave = async () => {
    setSaving(true);
    try {
      const updated = await updateContent(id, {
        title: editTitle,
        body: editBody,
      });
      setContent(updated);
      setEditing(false);
    } catch (e) {
      console.error(e);
    } finally {
      setSaving(false);
    }
  };

  const handleAction = async (
    action: "approve" | "reject" | "publish"
  ) => {
    setActionLoading(action);
    try {
      const fn = { approve: approveContent, reject: rejectContent, publish: publishContent };
      const updated = await fn[action](id);
      setContent(updated);
    } catch (e) {
      console.error(e);
    } finally {
      setActionLoading(null);
    }
  };

  if (!content) {
    return (
      <div className="flex items-center justify-center h-64">
        <p className="text-muted-foreground">로딩 중...</p>
      </div>
    );
  }

  interface ReviewData {
    passed: boolean;
    score: number;
    issues: string[];
    warnings: string[];
  }

  const meta = content.metadata as Record<string, unknown> | null;
  const review: ReviewData | undefined = meta?.review
    ? (meta.review as ReviewData)
    : undefined;
  const tags: string[] = meta?.tags ? (meta.tags as string[]) : [];

  return (
    <div className="space-y-6 max-w-4xl">
      {/* 헤더 */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="sm" onClick={() => router.push("/contents")}>
            &larr; 목록
          </Button>
          <Badge variant={STATUS_VARIANTS[content.status] ?? "secondary"}>
            {STATUS_LABELS[content.status] ?? content.status}
          </Badge>
        </div>

        {/* 액션 버튼 */}
        <div className="flex gap-2">
          {content.status === "reviewing" && (
            <>
              <Button
                variant="destructive"
                size="sm"
                disabled={actionLoading !== null}
                onClick={() => handleAction("reject")}
              >
                {actionLoading === "reject" ? "처리 중..." : "반려"}
              </Button>
              <Button
                size="sm"
                disabled={actionLoading !== null}
                onClick={() => handleAction("approve")}
              >
                {actionLoading === "approve" ? "처리 중..." : "승인"}
              </Button>
            </>
          )}
          {content.status === "approved" && (
            <Button
              size="sm"
              disabled={actionLoading !== null}
              onClick={() => handleAction("publish")}
            >
              {actionLoading === "publish" ? "게시 중..." : "즉시 게시"}
            </Button>
          )}
        </div>
      </div>

      {/* 메타 정보 */}
      <Card>
        <CardContent className="pt-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div>
              <span className="text-muted-foreground">플랫폼</span>
              <p className="font-medium">{content.platform}</p>
            </div>
            <div>
              <span className="text-muted-foreground">유형</span>
              <p className="font-medium">{content.content_type}</p>
            </div>
            <div>
              <span className="text-muted-foreground">생성일</span>
              <p className="font-medium">
                {content.created_at
                  ? new Date(content.created_at).toLocaleString("ko-KR")
                  : "-"}
              </p>
            </div>
            <div>
              <span className="text-muted-foreground">게시일</span>
              <p className="font-medium">
                {content.published_at
                  ? new Date(content.published_at).toLocaleString("ko-KR")
                  : "-"}
              </p>
            </div>
          </div>
          {content.published_url && (
            <div className="mt-4">
              <span className="text-sm text-muted-foreground">게시 URL: </span>
              <a
                href={content.published_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-blue-600 underline"
              >
                {content.published_url}
              </a>
            </div>
          )}
        </CardContent>
      </Card>

      {/* 검수 결과 */}
      {review && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">자동 검수 결과</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-4 mb-3">
              <Badge variant={review.passed ? "default" : "destructive"}>
                {review.passed ? "통과" : "실패"}
              </Badge>
              <span className="text-sm">점수: {review.score}/100</span>
            </div>
            {review.issues.length > 0 && (
              <div className="mb-2">
                <p className="text-sm font-medium text-destructive">이슈:</p>
                <ul className="list-disc list-inside text-sm text-destructive">
                  {review.issues.map((issue, i) => (
                    <li key={i}>{issue}</li>
                  ))}
                </ul>
              </div>
            )}
            {review.warnings.length > 0 && (
              <div>
                <p className="text-sm font-medium text-yellow-600">경고:</p>
                <ul className="list-disc list-inside text-sm text-yellow-600">
                  {review.warnings.map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </ul>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* 콘텐츠 편집 */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="text-base">콘텐츠</CardTitle>
          {!editing ? (
            <Button variant="outline" size="sm" onClick={() => setEditing(true)}>
              수정
            </Button>
          ) : (
            <div className="flex gap-2">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setEditing(false);
                  setEditTitle(content.title);
                  setEditBody(content.body);
                }}
              >
                취소
              </Button>
              <Button size="sm" onClick={handleSave} disabled={saving}>
                {saving ? "저장 중..." : "저장"}
              </Button>
            </div>
          )}
        </CardHeader>
        <CardContent className="space-y-4">
          {editing ? (
            <>
              <div className="space-y-2">
                <Label>제목</Label>
                <Input
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label>본문</Label>
                <Textarea
                  value={editBody}
                  onChange={(e) => setEditBody(e.target.value)}
                  rows={20}
                  className="font-mono text-sm"
                />
              </div>
            </>
          ) : (
            <>
              <h2 className="text-xl font-bold">{content.title}</h2>
              <Separator />
              <div
                className="prose prose-sm max-w-none"
                dangerouslySetInnerHTML={{ __html: content.body }}
              />
            </>
          )}
        </CardContent>
      </Card>

      {/* 태그 */}
      {tags.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">태그</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-2">
              {tags.map((tag) => (
                <Badge key={tag} variant="secondary">
                  {tag}
                </Badge>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
