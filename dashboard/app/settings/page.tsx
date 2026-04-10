"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  fetchShopConfig,
  updateShopInfo,
  updateTone,
  addService,
} from "@/lib/api";

export default function SettingsPage() {
  // 샵 정보
  const [shopName, setShopName] = useState("");
  const [shopAddress, setShopAddress] = useState("");
  const [shopPhone, setShopPhone] = useState("");
  const [shopDescription, setShopDescription] = useState("");
  const [shopSaving, setShopSaving] = useState(false);

  // 톤앤매너
  const [brandVoice, setBrandVoice] = useState("");
  const [formality, setFormality] = useState("존댓말");
  const [emojiUsage, setEmojiUsage] = useState("");
  const [targetAudience, setTargetAudience] = useState("");
  const [forbiddenWords, setForbiddenWords] = useState("");
  const [toneSaving, setToneSaving] = useState(false);

  // 시술 메뉴
  const [services, setServices] = useState<
    { name: string; price: number; description: string }[]
  >([]);
  const [newServiceName, setNewServiceName] = useState("");
  const [newServicePrice, setNewServicePrice] = useState("");
  const [newServiceDesc, setNewServiceDesc] = useState("");

  const [saved, setSaved] = useState<string | null>(null);

  useEffect(() => {
    fetchShopConfig()
      .then((config) => {
        const shop = config.shop as Record<string, unknown>;
        const tone = config.tone as Record<string, unknown>;

        setShopName((shop.name as string) || "");
        setShopAddress((shop.address as string) || "");
        setShopPhone((shop.phone as string) || "");
        setShopDescription((shop.description as string) || "");
        setServices(
          (shop.services as { name: string; price: number; description: string }[]) || []
        );

        setBrandVoice((tone.brand_voice as string) || "");
        setFormality((tone.formality as string) || "존댓말");
        setEmojiUsage((tone.emoji_usage as string) || "");
        setTargetAudience((tone.target_audience as string) || "");
        setForbiddenWords(
          ((tone.forbidden_words as string[]) || []).join(", ")
        );
      })
      .catch(console.error);
  }, []);

  const showSaved = (msg: string) => {
    setSaved(msg);
    setTimeout(() => setSaved(null), 2000);
  };

  const handleSaveShop = async () => {
    setShopSaving(true);
    try {
      await updateShopInfo({
        name: shopName,
        address: shopAddress,
        phone: shopPhone,
        description: shopDescription,
      });
      showSaved("샵 정보 저장 완료");
    } catch (e) {
      console.error(e);
    } finally {
      setShopSaving(false);
    }
  };

  const handleSaveTone = async () => {
    setToneSaving(true);
    try {
      await updateTone({
        brand_voice: brandVoice,
        formality,
        emoji_usage: emojiUsage,
        target_audience: targetAudience,
        forbidden_words: forbiddenWords
          .split(",")
          .map((w) => w.trim())
          .filter(Boolean),
      });
      showSaved("톤앤매너 저장 완료");
    } catch (e) {
      console.error(e);
    } finally {
      setToneSaving(false);
    }
  };

  const handleAddService = async () => {
    if (!newServiceName) return;
    try {
      const result = await addService({
        name: newServiceName,
        price: Number(newServicePrice) || 0,
        description: newServiceDesc,
      });
      setServices(
        result.services as { name: string; price: number; description: string }[]
      );
      setNewServiceName("");
      setNewServicePrice("");
      setNewServiceDesc("");
      showSaved("시술 메뉴 추가 완료");
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold">샵 설정</h1>

      {saved && (
        <div className="p-3 rounded-lg bg-green-50 text-green-700 text-sm border border-green-200">
          {saved}
        </div>
      )}

      {/* 샵 기본 정보 */}
      <Card>
        <CardHeader>
          <CardTitle>기본 정보</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label>샵 이름</Label>
            <Input
              value={shopName}
              onChange={(e) => setShopName(e.target.value)}
              placeholder="예: 뷰티살롱 블랑"
            />
          </div>
          <div className="space-y-2">
            <Label>주소</Label>
            <Input
              value={shopAddress}
              onChange={(e) => setShopAddress(e.target.value)}
              placeholder="예: 서울시 강남구 테헤란로 123"
            />
          </div>
          <div className="space-y-2">
            <Label>전화번호</Label>
            <Input
              value={shopPhone}
              onChange={(e) => setShopPhone(e.target.value)}
              placeholder="예: 02-1234-5678"
            />
          </div>
          <div className="space-y-2">
            <Label>샵 소개</Label>
            <Textarea
              value={shopDescription}
              onChange={(e) => setShopDescription(e.target.value)}
              rows={3}
              placeholder="샵에 대한 간단한 소개를 작성해주세요."
            />
          </div>
          <Button onClick={handleSaveShop} disabled={shopSaving}>
            {shopSaving ? "저장 중..." : "저장"}
          </Button>
        </CardContent>
      </Card>

      {/* 톤앤매너 */}
      <Card>
        <CardHeader>
          <CardTitle>톤앤매너</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label>브랜드 보이스</Label>
            <Input
              value={brandVoice}
              onChange={(e) => setBrandVoice(e.target.value)}
              placeholder="예: 친근하고 전문적인"
            />
          </div>
          <div className="space-y-2">
            <Label>말투</Label>
            <Select value={formality} onValueChange={(v) => v && setFormality(v)}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="존댓말">존댓말</SelectItem>
                <SelectItem value="반말">반말</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-2">
            <Label>이모지 사용</Label>
            <Input
              value={emojiUsage}
              onChange={(e) => setEmojiUsage(e.target.value)}
              placeholder="예: 적절히 사용"
            />
          </div>
          <div className="space-y-2">
            <Label>타겟 독자</Label>
            <Input
              value={targetAudience}
              onChange={(e) => setTargetAudience(e.target.value)}
              placeholder="예: 20~40대 여성"
            />
          </div>
          <div className="space-y-2">
            <Label>금칙어 (쉼표로 구분)</Label>
            <Input
              value={forbiddenWords}
              onChange={(e) => setForbiddenWords(e.target.value)}
              placeholder="예: 최저가, 무조건, 100%"
            />
          </div>
          <Button onClick={handleSaveTone} disabled={toneSaving}>
            {toneSaving ? "저장 중..." : "저장"}
          </Button>
        </CardContent>
      </Card>

      {/* 시술 메뉴 */}
      <Card>
        <CardHeader>
          <CardTitle>시술 메뉴</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {services.length > 0 && (
            <div className="space-y-2">
              {services.map((s, i) => (
                <div
                  key={i}
                  className="flex items-center justify-between p-3 rounded-lg bg-muted text-sm"
                >
                  <div>
                    <span className="font-medium">{s.name}</span>
                    <span className="text-muted-foreground ml-2">
                      {s.description}
                    </span>
                  </div>
                  <span className="font-medium">
                    {s.price?.toLocaleString()}원
                  </span>
                </div>
              ))}
            </div>
          )}

          <Separator />

          <p className="text-sm font-medium">새 메뉴 추가</p>
          <div className="grid grid-cols-3 gap-3">
            <div className="space-y-1">
              <Label className="text-xs">시술명</Label>
              <Input
                value={newServiceName}
                onChange={(e) => setNewServiceName(e.target.value)}
                placeholder="커트"
              />
            </div>
            <div className="space-y-1">
              <Label className="text-xs">가격 (원)</Label>
              <Input
                type="number"
                value={newServicePrice}
                onChange={(e) => setNewServicePrice(e.target.value)}
                placeholder="20000"
              />
            </div>
            <div className="space-y-1">
              <Label className="text-xs">설명</Label>
              <Input
                value={newServiceDesc}
                onChange={(e) => setNewServiceDesc(e.target.value)}
                placeholder="여성 커트"
              />
            </div>
          </div>
          <Button variant="outline" onClick={handleAddService}>
            메뉴 추가
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
