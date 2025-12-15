import { useState, KeyboardEvent, useEffect, useRef } from "react";
import { Send, ExternalLink } from "lucide-react";
import { useLocation } from "wouter";
import { CollapsibleBanner } from "./CollapsibleBanner";
import * as Popover from "@radix-ui/react-popover";
import { Command } from "cmdk";
import logoImage from "../../public/images/mascot.png";
import gachonLogo from "../../public/images/mudangee.png";
import TimeGreeting from "./TimeGreeting";

export interface Category {
  id: string;
  label: string;
}

export interface WelcomeScreenProps {
  categories: Category[];
  onSearch?: (query: string) => void;
  onCategorySelect?: (categoryId: string) => void;
}

type AutoCompleteItem = { id: string; label: string };

const CHOSUNG_SET = new Set([
  "ㄱ",
  "ㄲ",
  "ㄴ",
  "ㄷ",
  "ㄸ",
  "ㄹ",
  "ㅁ",
  "ㅂ",
  "ㅃ",
  "ㅅ",
  "ㅆ",
  "ㅇ",
  "ㅈ",
  "ㅉ",
  "ㅊ",
  "ㅋ",
  "ㅌ",
  "ㅍ",
  "ㅎ",
]);

function isChosungInput(text: string) {
  const t = text.trim();
  if (!t) return false;

  for (let i = 0; i < t.length; i++) {
    if (!CHOSUNG_SET.has(t.charAt(i))) {
      return false;
    }
  }
  return true;
}

async function fetchAutocomplete(query: string): Promise<{
  resolvedCategory: string | null;
  items: AutoCompleteItem[];
}> {
  const params = new URLSearchParams({ query, limit: "10" });
  const res = await fetch(`/api/autocomplete?${params.toString()}`);
  if (!res.ok) return { resolvedCategory: null, items: [] };

  const data = await res.json();

  const resolvedCategory =
    typeof data?.resolvedCategory === "string" ? data.resolvedCategory : null;

  const suggestions: string[] = Array.isArray(data?.suggestions)
    ? data.suggestions
    : [];

  const items = suggestions.map((label, idx) => ({
    id: `api-${idx}-${label}`,
    label,
  }));

  return { resolvedCategory, items };
}

export function WelcomeScreen({
  categories,
  onSearch,
  onCategorySelect,
}: WelcomeScreenProps) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [suggestions, setSuggestions] = useState<
    { id: string; label: string }[]
  >([]);
  const inputRef = useRef<HTMLInputElement>(null);
  const [activeMealTab, setActiveMealTab] = useState("vision");

  console.log(
    "POPOVER open =",
    open,
    "query =",
    query,
    "suggestions =",
    suggestions.length
  );

  // 인기 검색어 목록
  const popularSearches = [
    { id: "pop1", label: "도서관 열람실 현황" },
    { id: "pop2", label: "강의실 배정 조회" },
    { id: "pop3", label: "장학금 신청" },
  ];

  const handleFocus = () => {
    setOpen(true);
    updateSuggestions(query); // query가 있으면 서버 추천, 없으면 인기 검색어
  };

  const debounceRef = useRef<number | null>(null);

  const reqSeqRef = useRef(0);

  const updateSuggestions = (searchQuery = query) => {
    const q = searchQuery.trim();

    if (!q) {
      setSuggestions(popularSearches);
      return;
    }

    if (debounceRef.current) {
      window.clearTimeout(debounceRef.current);
    }

    debounceRef.current = window.setTimeout(async () => {
      const mySeq = ++reqSeqRef.current; // ✅ 이번 요청 번호

      try {
        const { resolvedCategory, items } = await fetchAutocomplete(q);

        // ✅ 내가 최신 요청이 아니면 버림 (핵심)
        if (mySeq !== reqSeqRef.current) return;

        const base = resolvedCategory ?? q;

        const fallbackSuggestions = [
          { id: "sug-search", label: `${base} 검색하기` },
          { id: "sug-info", label: `${base} 정보` },
          { id: "sug-view", label: `${base} 조회` },
        ];

        // ✅ items가 있으면 items만 보여주기 (중복/착시 방지)
        if (items.length > 0) {
          setSuggestions(items);
        } else {
          setSuggestions(fallbackSuggestions);
        }

        // ✅ 혹시 open이 꺼져 있으면 다시 켜기(안전장치)
        setOpen(true);
      } catch (e) {
        if (mySeq !== reqSeqRef.current) return;
        console.error(e);
        setSuggestions([
          { id: "sug-search", label: `${q} 검색하기` },
          { id: "sug-info", label: `${q} 정보` },
          { id: "sug-view", label: `${q} 조회` },
        ]);
        setOpen(true);
      }
    }, 150);
  };

  // 검색 실행
  const handleSearch = () => {
    if (query.trim() && onSearch) {
      onSearch(query);
      setOpen(false);
    }
  };

  // 키보드 이벤트 처리
  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      handleSearch();
    }
  };

  // 카테고리 선택 처리
  const handleCategoryClick = (categoryId: string) => {
    onCategorySelect?.(categoryId);
  };

  // 오늘 날짜 포맷팅
  const getFormattedDate = () => {
    const today = new Date();
    const year = today.getFullYear();
    const month = String(today.getMonth() + 1).padStart(2, "0");
    const day = String(today.getDate()).padStart(2, "0");
    const weekdays = ["일", "월", "화", "수", "목", "금", "토"];
    const dayOfWeek = weekdays[today.getDay()];
    return `${year}년 ${month}월 ${day}일 (${dayOfWeek})`;
  };

  // 폰트 스타일 추가
  useEffect(() => {
    const style = document.createElement("style");
    style.textContent = `
      @font-face {
        font-family: 'PresentationLight';
        src: url('https://cdn.jsdelivr.net/gh/projectnoonnu/2404@1.0/Freesentation-3Light.woff2') format('woff2');
        font-weight: 300;
        font-display: swap;
      }
      @font-face {
        font-family: 'Presentation';
        src: url('https://cdn.jsdelivr.net/gh/projectnoonnu/2404@1.0/Freesentation-5Medium.woff2') format('woff2');
        font-weight: 500;
        font-display: swap;
      }
      .search-input {
        font-family: 'PresentationLight', sans-serif;
        font-size: 1.125rem;
      }
      .hashtag {
        font-family: 'Presentation', sans-serif;
        font-size: 1rem;
      }
    `;
    document.head.appendChild(style);

    return () => {
      document.head.removeChild(style);
    };
  }, []);

  // 학식 메뉴 데이터
  const mealTabs = [
    {
      id: "vision",
      label: "비전타워",
      menus: [
        { item: "참치마요덮밥", price: "5,200원" },
        { item: "미역국", price: "1,000원" },
      ],
    },
    {
      id: "graduate",
      label: "교육대학원",
      menus: [
        { item: "직화불고기", price: "5,500원" },
        { item: "잡곡밥", price: "1,000원" },
      ],
    },
    {
      id: "dorm",
      label: "기숙사",
      menus: [
        { item: "치즈돈가스", price: "5,700원" },
        { item: "양배추샐러드", price: "1,200원" },
      ],
    },
  ];

  const activeMeal = mealTabs.find((tab) => tab.id === activeMealTab);
  const [location] = useLocation();

  // Add/remove class to prevent scrolling when component mounts/unmounts
  useEffect(() => {
    if (location === "/") {
      // Add classes to both html and body for maximum compatibility
      document.documentElement.classList.add("welcome-screen-active");
      document.body.classList.add("welcome-screen-active");

      // Store original styles to restore later
      const originalStyles = {
        html: {
          overflow: document.documentElement.style.overflow,
          position: document.documentElement.style.position,
          height: document.documentElement.style.height,
          width: document.documentElement.style.width,
          top: document.documentElement.style.top,
          left: document.documentElement.style.left,
          right: document.documentElement.style.right,
          bottom: document.documentElement.style.bottom,
        },
        body: {
          overflow: document.body.style.overflow,
          position: document.body.style.position,
          height: document.body.style.height,
          width: document.body.style.width,
          top: document.body.style.top,
          left: document.body.style.left,
          right: document.body.style.right,
          bottom: document.body.style.bottom,
        },
      };

      // Apply styles directly to ensure they take effect
      Object.assign(document.documentElement.style, {
        overflow: "hidden",
        position: "fixed",
        height: "100%",
        width: "100%",
        top: "0",
        left: "0",
        right: "0",
        bottom: "0",
      });

      Object.assign(document.body.style, {
        overflow: "hidden",
        position: "fixed",
        height: "100%",
        width: "100%",
        top: "0",
        left: "0",
        right: "0",
        bottom: "0",
      });

      // Prevent all possible scroll events
      const preventDefault = (e: Event) => {
        // 🔑 입력 관련 요소는 절대 막지 않는다
        if (
          e.target &&
          ["INPUT", "TEXTAREA"].includes((e.target as HTMLElement).tagName)
        ) {
          return;
        }

        e.preventDefault();
        e.stopPropagation();
        return false;
      };

      // Add all possible scroll-related event listeners
      const events = [
        "touchmove",
        "touchstart",
        "touchend",
        "touchcancel",
        "wheel",
        "mousewheel",
        "DOMMouseScroll",
        "MozMousePixelScroll",
        "scroll",
      ];

      events.forEach((event) => {
        document.addEventListener(event, preventDefault, {
          passive: false,
          capture: true,
        });
        window.addEventListener(event, preventDefault, {
          passive: false,
          capture: true,
        });
      });

      // Cleanup function
      return () => {
        // Restore original styles
        Object.assign(document.documentElement.style, originalStyles.html);
        Object.assign(document.body.style, originalStyles.body);

        // Remove all event listeners
        events.forEach((event) => {
          document.removeEventListener(event, preventDefault, {
            capture: true,
          } as any);
          window.removeEventListener(event, preventDefault, {
            capture: true,
          } as any);
        });

        // Remove classes
        document.documentElement.classList.remove("welcome-screen-active");
        document.body.classList.remove("welcome-screen-active");
      };
    }
  }, [location]);

  return (
    <div className="relative min-h-screen px-4 py-8">
      {/* 왼쪽 배너 */}
      <div className="hidden xl:flex flex-col gap-6 w-[420px] fixed left-20 top-32">
        <TimeGreeting />
      </div>

      {/* 메인 콘텐츠 */}
      <div className="container mx-auto flex flex-col items-center justify-center min-h-[calc(100vh-100px)]">
        <div className="w-full max-w-3xl mx-auto text-center">
          {/* 로고 */}
          <div className="flex justify-center mb-6">
            <img
              src={logoImage}
              alt="AI 도우미"
              className="h-48 w-40 md:w-56 object-contain"
              style={{ minHeight: "200px" }}
              data-testid="logo-mascot"
            />
          </div>

          {/* 검색창 */}
          <div className="w-full max-w-3xl mx-auto mb-5">
            <div
              className="p-[1.5px] rounded-full"
              style={{
                background:
                  "linear-gradient(90deg, #2F5093, #6AB7EC, #92C157, #EAA93D)",
                boxShadow: "0 3px 4px rgba(0, 0, 0, 0.18)",
              }}
            >
              <div className="relative w-full">
                <Popover.Root open={open} onOpenChange={setOpen}>
                  <Popover.Anchor asChild>
                    <div className="relative w-full">
                      <input
                        ref={inputRef}
                        type="text"
                        value={query}
                        onChange={(e) => {
                          const value = e.target.value;
                          setQuery(value);
                          setOpen(true);
                          updateSuggestions(value);
                        }}
                        onCompositionEnd={(e) => {
                          // ✅ 한글 입력 확정 시점
                          const value = (e.target as HTMLInputElement).value;
                          setQuery(value);
                          setOpen(true);
                          updateSuggestions(value);
                        }}
                        onKeyDown={handleKeyDown}
                        onFocus={handleFocus}
                        onClick={(e) => {
                          e.stopPropagation();
                          setOpen(true);
                        }}
                        placeholder="무엇이든 물어보세요"
                        className="w-full h-12 pl-4 pr-12 rounded-full bg-white dark:bg-slate-800 border-none outline-none text-base placeholder-gray-400 dark:placeholder-gray-500 search-input dark:text-white"
                      />
                      <button
                        onClick={handleSearch}
                        disabled={!query.trim()}
                        className="absolute right-2 top-1/2 -translate-y-1/2 p-2 rounded-full text-gray-500 hover:text-primary dark:text-gray-400 dark:hover:text-blue-400 transition-colors"
                        aria-label="검색"
                      >
                        <Send className="h-5 w-5" />
                      </button>
                    </div>
                  </Popover.Anchor>
                  <Popover.Portal>
                    <Popover.Content
                      className="w-full mt-1 bg-white dark:bg-slate-800 rounded-lg shadow-xl overflow-hidden border border-gray-100 dark:border-slate-700 z-50"
                      align="start"
                      sideOffset={5}
                      style={{ width: "var(--radix-popover-trigger-width)" }} // ✅ 이 줄이 핵심
                      onOpenAutoFocus={(e) => e.preventDefault()}
                      onPointerDownOutside={(e) => {
                        // if (
                        //   inputRef.current &&
                        //   !inputRef.current.contains(e.target as Node)
                        // ) {
                        //   setOpen(false);
                        // }
                      }}
                    >
                      <div className="w-full max-h-[300px] overflow-y-auto">
                        {suggestions.length > 0 ? (
                          suggestions.map((suggestion) => (
                            <button
                              key={suggestion.id}
                              type="button"
                              onMouseDown={(e) => {
                                // ✅ blur로 popover 닫히는 것 방지
                                e.preventDefault();
                              }}
                              onClick={() => {
                                setQuery(suggestion.label);
                                setOpen(false);
                                onSearch?.(suggestion.label);
                              }}
                              className="w-full px-4 py-2 text-sm text-gray-700 dark:text-gray-200 hover:bg-blue-50 dark:hover:bg-slate-700 cursor-pointer flex items-center text-left"
                            >
                              {suggestion.label}
                            </button>
                          ))
                        ) : query.length > 0 ? (
                          <div className="px-4 py-2 text-sm text-gray-500 dark:text-gray-400">
                            검색어와 일치하는 결과가 없습니다.
                          </div>
                        ) : null}
                      </div>
                    </Popover.Content>
                  </Popover.Portal>
                </Popover.Root>
              </div>
            </div>

            {/* Category Grid */}
            <div className="w-full flex justify-center whitespace-nowrap mt-6">
              <div className="flex flex-nowrap gap-3 overflow-x-auto scrollbar-hide px-4 pb-3 w-max">
                {categories.map((category) => (
                  <button
                    key={category.id}
                    className="flex items-center gap-1  leading-none
                  hashtag rounded-full bg-white/40 backdrop-blur-md px-5 py-2
                   text-sm shadow-sm border border-[#E4E4E7] 
                   hover:bg-white/60 hover:shadow-md transition-all
                    duration-200 dark:bg-slate-800 dark:border-slate-700
                     dark:text-slate-200 dark:hover:bg-slate-700"
                    onClick={() => handleCategoryClick(category.id)}
                    data-testid={`welcome-category-${category.id}`}
                  >
                    {category.label}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* 우측 배너 (데스크톱 전용) */}
        <div className="hidden xl:flex flex-col gap-6 w-[380px] fixed right-8 top-32">
          {/* 오늘의 학식 배너 */}
          <CollapsibleBanner
            title="오늘의 학식"
            subtitle={getFormattedDate()}
            badgeText="업데이트 예정"
            defaultExpanded={false}
            className="shadow-none"
          >
            <p className="text-sm text-muted-foreground dark:text-slate-300 mb-4">
              백엔드 연동 후 실시간으로 각 식당의 메뉴와 가격이 자동으로
              보여집니다.
            </p>

            <div className="flex gap-2 mb-4">
              {mealTabs.map((tab) => (
                <button
                  key={tab.id}
                  className={`flex-1 rounded-2xl border px-3 py-2 text-sm font-medium transition-colors ${
                    activeMealTab === tab.id
                      ? "bg-blue-600 text-white border-blue-600"
                      : "bg-gray-100 border-gray-200 text-gray-700 hover:bg-gray-200 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-700"
                  }`}
                  onClick={() => setActiveMealTab(tab.id)}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <div className="space-y-3">
              {activeMeal?.menus.map((menu, index) => (
                <div
                  key={index}
                  className="flex justify-between items-center p-3 bg-gray-50 dark:bg-slate-800 rounded-lg"
                >
                  <span className="font-medium text-gray-800 dark:text-gray-200">
                    {menu.item}
                  </span>
                  <span className="text-sm text-gray-600 dark:text-gray-400">
                    {menu.price}
                  </span>
                </div>
              ))}
            </div>
          </CollapsibleBanner>

          {/* 학사 일정 배너 */}
          <CollapsibleBanner
            title="오늘의 학사일정"
            subtitle={getFormattedDate()}
            badgeText="업데이트 예정"
            defaultExpanded={false}
            className="shadow-none"
          >
            <p className="banner-content text-sm text-muted-foreground dark:text-slate-300 mb-4">
              백엔드 연동 후 오늘 진행 중인 주요 학사 일정을 자동으로 알려줄
              예정입니다.
            </p>
            <div className="space-y-3">
              {[
                { time: "09:00 - 17:00", event: "2024학년도 2학기 수강신청" },
                { time: "10:30 - 12:00", event: "캡스톤 디자인 발표회" },
                { time: "14:00 - 16:00", event: "학부 연구생 모집 설명회" },
              ].map((item, index) => (
                <div
                  key={index}
                  className="p-4 rounded-2xl bg-muted/50 dark:bg-slate-800 border border-muted-foreground/20 dark:border-slate-700"
                >
                  <div className="flex items-start gap-3">
                    <div className="banner-content bg-primary/10 dark:bg-primary/20 text-primary dark:text-blue-300 rounded-lg px-2.5 py-1 text-xs font-medium">
                      {item.time}
                    </div>
                    <p className="banner-content text-sm font-medium text-foreground dark:text-white">
                      {item.event}
                    </p>
                  </div>
                </div>
              ))}
            </div>
            <p className="banner-content text-xs text-muted-foreground dark:text-slate-400 text-center mt-4">
              * 학사일정은 추후 시스템 연동 후 자동 갱신됩니다.
            </p>
          </CollapsibleBanner>
        </div>

        {/* 무당이 로고 - 버튼과 분리된 별도의 컨테이너 */}
        <a
          href="https://www.gachon.ac.kr/kor/index.do"
          target="_blank"
          rel="noopener noreferrer"
          className="fixed left-12 bottom-7 z-20 h-28 w-28 transition-transform hover:scale-105"
        >
          <img
            src={gachonLogo}
            alt="Gachon University"
            className="h-full w-full object-contain"
          />
        </a>

        {/* 가천대학교 버튼 */}
        <div className="fixed left-20 bottom-8 z-10">
          <a
            href="https://www.gachon.ac.kr/kor/index.do"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-3 bg-white dark:bg-slate-800 pl-16 pr-6 py-2.5 rounded-full shadow-lg hover:shadow-xl transition-all duration-200 border border-slate-200 dark:border-slate-700 hover:border-blue-500 dark:hover:border-blue-600"
          >
            <span className="text-2xl font-bold text-gray-800 dark:text-gray-200">
              가천대학교
            </span>
            <ExternalLink className="h-5 w-5 text-gray-400 hover:text-blue-500 transition-colors" />
          </a>
        </div>
      </div>
    </div>
  );
}
