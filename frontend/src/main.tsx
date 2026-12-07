import React, { useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowUpRight,
  BarChart3,
  Bell,
  Building2,
  Check,
  ChevronRight,
  CircleHelp,
  Download,
  FileText,
  Globe2,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  MessageSquare,
  Moon,
  Plus,
  Radar,
  Search,
  Settings2,
  ShieldCheck,
  Sparkles,
  Sun,
  Target,
  Users,
  WandSparkles,
  Workflow,
  X,
} from "lucide-react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import "./style.css";

type B = {
  id: string;
  name: string;
  category: string;
  stage: string;
  score: number | null;
  suppressed: boolean;
  data: Record<string, any>;
  records?: R[];
};
type R = {
  id: string;
  kind: string;
  data: Record<string, any>;
  created: string;
  business_id?: string;
};
type Job = {
  id: string;
  kind: string;
  status: string;
  progress: number;
  attempts: number;
  result: Record<string, any>;
  created: string;
};
const api = async (path: string, method = "GET", body?: unknown) => {
  const response = await fetch("/api" + path, {
    method,
    credentials: "same-origin",
    headers: {
      "Content-Type": "application/json",
      "X-Requested-With": "LeadHunter",
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    let error: any;
    try {
      error = await response.json();
    } catch {
      error = { detail: await response.text().catch(() => "İşlem başarısız") };
    }
    throw new Error(
      typeof error.detail === "string"
        ? error.detail
        : JSON.stringify(error.detail || error),
    );
  }
  return response.json();
};
const money = (v: number) =>
  new Intl.NumberFormat("tr-TR", {
    style: "currency",
    currency: "TRY",
    maximumFractionDigits: 0,
  }).format(v || 0);
const date = (s: string) =>
  new Date(s).toLocaleString("tr-TR", { timeZone: "Europe/Istanbul" });
const iconMap: any = {
  overview: LayoutDashboard,
  discovery: Radar,
  map: MapPin,
  businesses: Building2,
  hot: Target,
  web: Globe2,
  social: Sparkles,
  studio: WandSparkles,
  messages: MessageSquare,
  crm: Users,
  proposals: FileText,
  automations: Workflow,
  reports: BarChart3,
  usage: Activity,
  settings: Settings2,
};
const navGroups = [
  {
    label: "KEŞİF VE ANALİZ",
    items: [
      ["overview", "Genel Bakış"],
      ["discovery", "Yeni Tarama"],
      ["map", "İşletme Haritası"],
      ["businesses", "Tüm İşletmeler"],
      ["hot", "Sıcak Müşteriler"],
      ["web", "Web Sitesi Fırsatları"],
      ["social", "Sosyal Medya Fırsatları"],
    ],
  },
  {
    label: "ÜRETİM VE SATIŞ",
    items: [
      ["studio", "Web Sitesi Stüdyosu"],
      ["messages", "Mesaj Merkezi"],
      ["crm", "CRM"],
      ["proposals", "Teklifler"],
    ],
  },
  {
    label: "ÇALIŞMA ALANI",
    items: [
      ["automations", "Otomasyonlar"],
      ["reports", "Raporlar"],
      ["usage", "API Kullanımı"],
      ["settings", "Ayarlar"],
    ],
  },
];
const titles: any = Object.fromEntries(navGroups.flatMap((g) => g.items));

function App() {
  const [user, setUser] = useState<any>(null),
    [ready, setReady] = useState(false),
    [page, setPage] = useState("overview"),
    [mobile, setMobile] = useState(false),
    [dark, setDark] = useState(localStorage.getItem("theme") === "dark");
  const [businesses, setBusinesses] = useState<B[]>([]),
    [dashboard, setDashboard] = useState<any>({}),
    [jobs, setJobs] = useState<Job[]>([]),
    [meta, setMeta] = useState<any>({ categories: [], stages: [] });
  const [selected, setSelected] = useState<B | null>(null),
    [adding, setAdding] = useState(false),
    [search, setSearch] = useState(""),
    [toast, setToast] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [records, setRecords] = useState<R[]>([]),
    [automations, setAutomations] = useState<any[]>([]),
    [integrations, setIntegrations] = useState<any[]>([]);
  const notify = (text: string) => {
    setToast(text);
    setTimeout(() => setToast(""), 5000);
  };
  const refresh = useCallback(async () => {
    const [b, d, j] = await Promise.all([
      api("/businesses"),
      api("/dashboard"),
      api("/jobs"),
    ]);
    setBusinesses(b);
    setDashboard(d);
    setJobs(j);
  }, []);
  useEffect(() => {
    api("/auth/me")
      .then(setUser)
      .catch(() => {})
      .finally(() => setReady(true));
    api("/meta")
      .then(setMeta)
      .catch(() => {});
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);
  useEffect(() => {
    if (!user) return;
    refresh().catch((e) => setError(e.message));
    const interval = setInterval(() => refresh().catch(() => {}), 5000);
    return () => clearInterval(interval);
  }, [user, refresh]);
  useEffect(() => {
    if (!user) return;
    const kind =
      page === "studio"
        ? "website_version"
        : page === "messages"
          ? "outreach_message"
          : page === "proposals"
            ? "proposal"
            : "daily_report";
    api("/records?kind=" + kind)
      .then(setRecords)
      .catch((e) => setError(e.message));
    if (page === "automations") api("/automations").then(setAutomations);
    if (page === "settings") api("/integrations").then(setIntegrations);
  }, [page, user]);
  const selectedId = selected?.id;
  const jobState = jobs.map((job) => `${job.id}:${job.status}`).join("|");
  useEffect(() => {
    if (!selectedId) return;
    let cancelled = false;
    api("/businesses/" + selectedId)
      .then((result) => {
        if (!cancelled) setSelected(result);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [selectedId, jobState]);
  const run = async (fn: () => Promise<any>, message = "İşlem tamamlandı") => {
    setBusy(true);
    setError("");
    try {
      await fn();
      await refresh();
      notify(message);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };
  const open = useCallback(async (id: string) => {
    try {
      setSelected(await api("/businesses/" + id));
    } catch (e: any) {
      setError(e.message);
    }
  }, []);
  const goto = (p: string) => {
    setPage(p);
    setMobile(false);
    setSearch("");
  };
  if (!ready)
    return (
      <div className="splash">
        <Radar size={40} />
        Çalışma alanı hazırlanıyor…
      </div>
    );
  if (!user) return <Auth onSuccess={() => api("/auth/me").then(setUser)} />;
  const filtered = businesses
    .filter((b) =>
      b.name.toLocaleLowerCase("tr").includes(search.toLocaleLowerCase("tr")),
    )
    .filter((b) => page !== "hot" || (b.score !== null && b.score >= 70))
    .filter((b) => page !== "web" || b.data.website_status === "absent")
    .filter(
      (b) =>
        page !== "social" ||
        (b.data.social_metrics?.posts_last_30_days != null &&
          b.data.social_metrics.posts_last_30_days < 6),
    );
  const activeJobs = jobs.filter((j) =>
    ["queued", "running"].includes(j.status),
  );
  return (
    <div className="shell">
      <aside className={mobile ? "sidebar open" : "sidebar"}>
        <a
          className="brand"
          href="#"
          onClick={(e) => {
            e.preventDefault();
            goto("overview");
          }}
        >
          <span className="brand-symbol">
            <Radar size={26} />
          </span>
          <span>
            {user.settings.brand}
            <small>AJANS ÇALIŞMA ALANI</small>
          </span>
        </a>
        <div className="workspace">
          <span className="avatar">
            {user.organization.slice(0, 2).toUpperCase()}
          </span>
          <div>
            <b>{user.organization}</b>
            <small>Yerel çalışma alanı</small>
          </div>
          <ChevronRight size={15} />
        </div>
        <nav>
          {navGroups.map((g) => (
            <div className="nav-group" key={g.label}>
              <p>{g.label}</p>
              {g.items.map(([id, label]) => {
                const Icon = iconMap[id];
                return (
                  <button
                    key={id}
                    className={page === id ? "nav-item active" : "nav-item"}
                    onClick={() => goto(id)}
                  >
                    <Icon size={18} />
                    <span>{label}</span>
                    {id === "hot" && dashboard.hot > 0 && (
                      <em>{dashboard.hot}</em>
                    )}
                  </button>
                );
              })}
            </div>
          ))}
        </nav>
        <div className="local-card">
          <ShieldCheck size={19} />
          <div>
            <b>Önce ücretsiz, önce yerel</b>
            <p>Ücretli servise otomatik geçiş yok.</p>
          </div>
        </div>
        <button
          className="user"
          onClick={() =>
            run(async () => {
              await api("/auth/logout", "POST");
              setUser(null);
            }, "Oturum kapatıldı")
          }
        >
          <span className="avatar small">{user.email[0].toUpperCase()}</span>
          <span>
            {user.email}
            <small>Yönetici</small>
          </span>
          <LogOut size={16} />
        </button>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="icon mobile-toggle"
              aria-label="Menüyü aç"
              onClick={() => setMobile(!mobile)}
            >
              <Menu size={20} />
            </button>
            <span>Çalışma alanı</span>
            <ChevronRight size={14} />
            <b>{titles[page]}</b>
          </div>
          <div className="top-actions">
            <span className="free-badge">YEREL SÜRÜM</span>
            <button
              className="icon"
              aria-label="Temayı değiştir"
              onClick={() => setDark(!dark)}
            >
              {dark ? <Sun size={19} /> : <Moon size={19} />}
            </button>
            <button
              className="icon"
              aria-label="Görevleri görüntüle"
              onClick={() => goto("discovery")}
            >
              <Bell size={19} />
              {activeJobs.length > 0 && <span className="notification-dot" />}
            </button>
            <span className="avatar small">{user.email[0].toUpperCase()}</span>
          </div>
        </header>
        <main>
          <div className="page-heading">
            <div>
              <div className="eyebrow">MÜŞTERİ KAZANIM PLATFORMU</div>
              <h1>{titles[page]}</h1>
              <p>
                {page === "overview"
                  ? "Doğru işletmeyi keşfedin. Kanıta dayalı fırsatları satışa dönüştürün."
                  : "Keşiften satışa, tüm çalışmalarınız tek bir yerde."}
              </p>
            </div>
            <div className="heading-actions">
              {page === "overview" || page === "businesses" ? (
                <>
                  <a className="btn secondary" href="/api/export/csv">
                    <Download size={16} />
                    Dışa aktar
                  </a>
                  <button className="btn" onClick={() => goto("discovery")}>
                    <Plus size={17} />
                    Yeni tarama
                  </button>
                </>
              ) : (
                <button
                  className="btn secondary"
                  onClick={() => setAdding(true)}
                >
                  <Plus size={16} />
                  İşletme ekle
                </button>
              )}
            </div>
          </div>
          {error && (
            <div className="alert error" role="alert">
              {error}
              <button aria-label="Hatayı kapat" onClick={() => setError("")}>
                <X size={16} />
              </button>
            </div>
          )}
          {page === "overview" && (
            <>
              <div className="insight-banner">
                <div className="insight-icon">
                  <Sparkles size={24} />
                </div>
                <div>
                  <b>Bir sonraki müşteriniz verilerin içinde.</b>
                  <p>
                    {dashboard.total
                      ? `${dashboard.total} işletmeden ${dashboard.hot} tanesi yüksek öncelikli. Eksik bilgileri doğrulayarak başlayın.`
                      : "İlk taramanızı oluşturun veya mevcut işletme listenizi içe aktarın. Gerçek veriler geldikçe fırsat alanınız oluşacak."}
                  </p>
                </div>
                <button onClick={() => goto("discovery")}>
                  Keşfe başla
                  <ChevronRight size={17} />
                </button>
              </div>
              <div className="stats-grid">
                <Stat
                  label="Toplam işletme"
                  value={dashboard.total || 0}
                  note={`${dashboard.today || 0} bugün eklendi`}
                  icon={Building2}
                  color="blue"
                />
                <Stat
                  label="Sıcak müşteri"
                  value={dashboard.hot || 0}
                  note="70+ öncelik puanı"
                  icon={Target}
                  color="orange"
                />
                <Stat
                  label="Web sitesi fırsatı"
                  value={dashboard.no_website || 0}
                  note="Site yokluğu doğrulanmış"
                  icon={Globe2}
                  color="purple"
                />
                <Stat
                  label="Gerçekleşen gelir"
                  value={money(dashboard.revenue)}
                  note="CRM'de kaydedilen satışlar"
                  icon={BarChart3}
                  color="green"
                />
              </div>
              <div className="dashboard-grid">
                <section className="card opportunity-card">
                  <CardTitle
                    title="Öncelikli fırsatlar"
                    sub="Son eklenen işletmeler ve dijital durumları"
                    action="Tümünü gör"
                    onAction={() => goto("businesses")}
                  />
                  <BusinessTable
                    businesses={[...businesses]
                      .sort((a, b) => (b.score ?? -1) - (a.score ?? -1))
                      .slice(0, 5)}
                    onOpen={open}
                  />
                </section>
                <section className="card">
                  <CardTitle
                    title="Satış hunisi"
                    sub="İşletmelerin güncel CRM dağılımı"
                  />
                  <div className="funnel">
                    {[
                      "Yeni keşfedildi",
                      "Analiz tamamlandı",
                      "Demo hazır",
                      "Teklif gönderildi",
                      "Satış gerçekleşti",
                    ].map((s, i) => {
                      const value = dashboard.stages?.[s] || 0;
                      return (
                        <div className="funnel-row" key={s}>
                          <div>
                            <span>{s}</span>
                            <b>{value}</b>
                          </div>
                          <div className="track">
                            <i
                              style={{
                                width:
                                  Math.max(
                                    2,
                                    dashboard.total
                                      ? (value / dashboard.total) * 100
                                      : 0,
                                  ) + "%",
                                background: [
                                  "#4263eb",
                                  "#6481f2",
                                  "#8b70d3",
                                  "#39a69a",
                                  "#258568",
                                ][i],
                              }}
                            />
                          </div>
                        </div>
                      );
                    })}
                    <p className="muted small-text">
                      Aşamalar yalnızca CRM kayıtlarından hesaplanır.
                    </p>
                  </div>
                </section>
              </div>
              <div className="dashboard-grid bottom-grid">
                <section className="card">
                  <CardTitle
                    title="Keşiften teklife"
                    sub="Çalışma alanınızın üretim durumu"
                  />
                  <div className="workflow-steps">
                    {[
                      [Radar, "İşletme keşfi", dashboard.total || 0],
                      [WandSparkles, "Site önizlemesi", dashboard.demos || 0],
                      [MessageSquare, "Mesaj taslağı", dashboard.drafts || 0],
                    ].map(([Icon, label, count]: any) => (
                      <div key={label}>
                        <Icon size={21} />
                        <strong>{count}</strong>
                        <span>{label}</span>
                      </div>
                    ))}
                  </div>
                </section>
                <section className="card">
                  <CardTitle
                    title="Verinin kaynağını bilin"
                    sub="Daha güvenilir analiz, daha doğru teklif"
                  />
                  <div className="quality-note">
                    <ShieldCheck size={28} />
                    <div>
                      <b>
                        {dashboard.unknown_website || 0} işletme doğrulama
                        bekliyor
                      </b>
                      <p>
                        OSM'de web sitesi listelenmemesi, işletmenin sitesinin
                        olmadığını kanıtlamaz. Puanlar satın alma olasılığı
                        değildir.
                      </p>
                    </div>
                  </div>
                </section>
              </div>
            </>
          )}
          {["businesses", "hot", "web", "social"].includes(page) && (
            <section className="card">
              <div className="table-toolbar">
                <label className="search-box">
                  <Search size={17} />
                  <input
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="İşletme adıyla ara…"
                  />
                </label>
                <span className="muted">{filtered.length} işletme</span>
                <button
                  className="btn secondary"
                  onClick={() => setAdding(true)}
                >
                  <Plus size={16} />
                  İşletme ekle
                </button>
              </div>
              <BusinessTable businesses={filtered} onOpen={open} />
            </section>
          )}
          {page === "discovery" && (
            <div className="two-column">
              <Discovery
                meta={meta}
                run={run}
                onStart={() => notify("Tarama kuyruğa alındı")}
              />
              <section className="card">
                <CardTitle
                  title="Tarama ve analiz görevleri"
                  sub="İlerleme, sonuç ve yeniden deneme"
                />
                <JobList
                  jobs={jobs}
                  action={(id, action) =>
                    run(() => api(`/jobs/${id}/${action}`, "POST"))
                  }
                />
              </section>
            </div>
          )}
          {page === "map" && (
            <section className="card">
              <CardTitle
                title="İşletme haritası"
                sub="Konumu bilinen kayıtlar • © OpenStreetMap contributors"
              />
              <MapView businesses={businesses} onOpen={open} />
            </section>
          )}
          {page === "crm" && (
            <>
              <div className="alert info">
                <Users size={18} />
                Aşama değişiklikleri işletme detayında kaydedilir. İletişim
                reddi olan işletmelerde taslak üretimi engellenir.
              </div>
              <div className="kanban">
                {meta.stages
                  .filter(
                    (s: string) =>
                      businesses.some((b) => b.stage === s) ||
                      [
                        "Yeni keşfedildi",
                        "Analiz tamamlandı",
                        "Demo hazır",
                        "Teklif gönderildi",
                        "Satış gerçekleşti",
                      ].includes(s),
                  )
                  .map((s: string) => (
                    <section className="kanban-column" key={s}>
                      <h3>
                        {s}
                        <span>
                          {businesses.filter((b) => b.stage === s).length}
                        </span>
                      </h3>
                      {businesses
                        .filter((b) => b.stage === s)
                        .map((b) => (
                          <button
                            className="lead-card"
                            key={b.id}
                            onClick={() => open(b.id)}
                          >
                            <span className="category">{b.category}</span>
                            <b>{b.name}</b>
                            <p>{b.data.address || "Adres belirtilmedi"}</p>
                            <div>
                              <Score value={b.score} />
                              <span>{money(b.data.deal_value)}</span>
                            </div>
                          </button>
                        ))}
                      {!businesses.some((b) => b.stage === s) && (
                        <p className="muted small-text">Henüz kayıt yok</p>
                      )}
                    </section>
                  ))}
              </div>
            </>
          )}
          {["studio", "messages", "proposals"].includes(page) && (
            <section className="card">
              <CardTitle
                title={
                  page === "studio"
                    ? "Oluşturulan site sürümleri"
                    : page === "messages"
                      ? "Onay bekleyen mesaj taslakları"
                      : "Teklif sürümleri"
                }
                sub="İşletme detayından yeni çalışma oluşturabilirsiniz."
              />
              {!records.length ? (
                <Empty
                  text="Henüz çalışma oluşturulmadı"
                  sub="Bir işletmeyi açın, analiz edin ve ilgili işlemi seçin."
                  action={() => goto("businesses")}
                  label="İşletmelere git"
                />
              ) : (
                <div className="record-grid">
                  {records.map((r) => (
                    <RecordCard
                      key={r.id}
                      record={r}
                      business={businesses.find((b) => b.id === r.business_id)}
                      onOpen={() => r.business_id && open(r.business_id)}
                    />
                  ))}
                </div>
              )}
            </section>
          )}
          {page === "automations" && (
            <div className="two-column">
              <AutomationForm
                run={run}
                after={() => api("/automations").then(setAutomations)}
              />
              <section className="card">
                <CardTitle
                  title="Otomasyonlar"
                  sub="Sunucu açıkken çalışır • İstanbul saati"
                />
                {!automations.length ? (
                  <Empty
                    text="Henüz otomasyon yok"
                    sub="Sıfır API maliyetli günlük raporla başlayabilirsiniz."
                  />
                ) : (
                  automations.map((a) => (
                    <div className="automation-row" key={a.id}>
                      <div>
                        <b>{a.name}</b>
                        <p>
                          {a.enabled ? "Etkin" : "Kapalı"} • {a.interval_hours}{" "}
                          saatte bir
                        </p>
                        <small>Sonraki: {date(a.next_run)}</small>
                      </div>
                      <div className="button-row">
                        <button
                          className="btn secondary"
                          onClick={() =>
                            run(async () => {
                              await api(
                                `/automations/${a.id}/${a.enabled ? "disable" : "enable"}`,
                                "POST",
                              );
                              setAutomations(await api("/automations"));
                            })
                          }
                        >
                          {a.enabled ? "Durdur" : "Etkinleştir"}
                        </button>
                        <button
                          className="btn secondary"
                          onClick={() =>
                            run(() => api(`/automations/${a.id}/run`, "POST"))
                          }
                        >
                          Şimdi çalıştır
                        </button>
                      </div>
                    </div>
                  ))
                )}
              </section>
            </div>
          )}
          {page === "reports" && (
            <div className="two-column">
              <section className="card">
                <CardTitle
                  title="Sektör dağılımı"
                  sub="Mevcut işletme kayıtları"
                />
                <div className="funnel">
                  {Object.entries(dashboard.categories || {}).map(
                    ([key, value]: any) => (
                      <div className="funnel-row" key={key}>
                        <div>
                          <span>{key}</span>
                          <b>{value}</b>
                        </div>
                        <div className="track">
                          <i
                            style={{
                              width:
                                (value / Math.max(1, dashboard.total)) * 100 +
                                "%",
                            }}
                          />
                        </div>
                      </div>
                    ),
                  )}
                  {!dashboard.total && (
                    <Empty
                      text="Rapor için veri bekleniyor"
                      sub="İşletme ekledikçe sektör dağılımı oluşur."
                    />
                  )}
                </div>
              </section>
              <section className="card">
                <CardTitle
                  title="Dışa aktarma ve günlük raporlar"
                  sub="CSV dosyası Excel ile açılabilir"
                />
                <div className="padded button-row">
                  <a className="btn secondary" href="/api/export/csv">
                    <Download size={16} />
                    CSV indir
                  </a>
                  <a className="btn secondary" href="/api/export/json">
                    JSON indir
                  </a>
                </div>
                {records.map((r) => (
                  <div className="padded" key={r.id}>
                    <b>{date(r.created)}</b>
                    <p>
                      {r.data.total_businesses ?? r.data.total ?? 0} işletme
                    </p>
                  </div>
                ))}
              </section>
            </div>
          )}
          {page === "usage" && (
            <>
              <div className="stats-grid">
                <Stat
                  label="API girişimleri"
                  value={dashboard.api_calls || 0}
                  note="Başarısız/rezerve dahil"
                  icon={Activity}
                  color="blue"
                />
                <Stat
                  label="Ölçülen AI token"
                  value={dashboard.tokens || 0}
                  note="Sağlayıcı yanıtlarından"
                  icon={Sparkles}
                  color="purple"
                />
                <Stat
                  label="Ücretli otomatik geçiş"
                  value="Kapalı"
                  note="Yalnızca seçilen sağlayıcı"
                  icon={ShieldCheck}
                  color="green"
                />
                <Stat
                  label="Kurallı analiz"
                  value="Ücretsiz"
                  note="Dış AI çağrısı gerektirmez"
                  icon={Check}
                  color="orange"
                />
              </div>
              <section className="card">
                <CardTitle
                  title="Sağlayıcı kullanım günlüğü"
                  sub={dashboard.cost_note}
                />
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Sağlayıcı</th>
                        <th>Durum</th>
                        <th>Token</th>
                        <th>Tarih</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(dashboard.usage || []).map((u: any, i: number) => (
                        <tr key={i}>
                          <td>{u.provider}</td>
                          <td>{u.status}</td>
                          <td>{u.tokens}</td>
                          <td>{date(u.created)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}
          {page === "settings" && (
            <Settings
              user={user}
              integrations={integrations}
              run={run}
              onSaved={() => api("/auth/me").then(setUser)}
              onImported={refresh}
            />
          )}
          <footer className="page-footer">
            <span>AI Lead Hunter · Yerel sürüm 0.1</span>
            <span>
              <ShieldCheck size={13} />
              Bilinmeyen veriler, bilinmeyen olarak kalır.
            </span>
          </footer>
        </main>
      </div>
      {toast && (
        <div className="toast" role="status">
          <Check size={18} />
          {toast}
        </div>
      )}
      {adding && (
        <Modal title="İşletme ekle" onClose={() => setAdding(false)}>
          <BusinessForm
            meta={meta}
            onSave={async (data: any) => {
              await api("/businesses", "POST", data);
              setAdding(false);
              await refresh();
              notify("İşletme eklendi");
            }}
          />
        </Modal>
      )}
      {selected && (
        <Detail
          business={selected}
          meta={meta}
          settings={user.settings}
          onClose={() => setSelected(null)}
          onRefresh={() => open(selected.id)}
          refresh={refresh}
          notify={notify}
        />
      )}
      {busy && (
        <div className="busy" role="status">
          İşleniyor…
        </div>
      )}
    </div>
  );
}

function Auth({ onSuccess }: { onSuccess: () => void }) {
  const [register, setRegister] = useState(true),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  return (
    <div className="auth">
      <div className="auth-story">
        <div className="brand">
          <span className="brand-symbol">
            <Radar />
          </span>
          AI Lead Hunter
        </div>
        <div>
          <div className="eyebrow">
            DAHA DOĞRU FIRSATLAR. DAHA İYİ GÖRÜŞMELER.
          </div>
          <h1>
            Bir sonraki
            <br />
            müşterinizi
            <br />
            <span>birlikte bulalım.</span>
          </h1>
          <p>
            İşletmeleri keşfedin, dijital ihtiyaçları kanıtlarla belirleyin ve
            satış sürecinizi tek yerden yönetin.
          </p>
          <div className="auth-tags">
            <span>
              <ShieldCheck size={16} />
              Yerel veri tabanı
            </span>
            <span>
              <Sparkles size={16} />
              Ücretsiz temel analiz
            </span>
          </div>
        </div>
        <small>Gerçek veriler. Açık kaynak altyapı. Kontrol sizde.</small>
      </div>
      <div className="auth-panel">
        <div className="auth-box">
          <span className="auth-label">ÇALIŞMA ALANINIZA HOŞ GELDİNİZ</span>
          <h2>
            {register
              ? "Ajansınız için yeni bir başlangıç"
              : "Kaldığınız yerden devam edin"}
          </h2>
          <p>
            {register
              ? "İlk hesabınızı oluşturun. Kart veya API anahtarı gerekmez."
              : "Hesabınızla giriş yapın."}
          </p>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              setBusy(true);
              setError("");
              const data = Object.fromEntries(new FormData(e.currentTarget));
              try {
                await api(
                  "/auth/" + (register ? "register" : "login"),
                  "POST",
                  data,
                );
                onSuccess();
              } catch (e: any) {
                setError(e.message);
              } finally {
                setBusy(false);
              }
            }}
          >
            {register && (
              <Field label="Ajans adı">
                <input
                  name="organization"
                  required
                  minLength={2}
                  placeholder="Örn. Atölye Dijital"
                />
              </Field>
            )}
            <Field label="E-posta">
              <input
                name="email"
                type="email"
                autoComplete="email"
                required
                placeholder="siz@ajansiniz.com"
              />
            </Field>
            <Field label="Parola">
              <input
                name="password"
                type="password"
                minLength={12}
                maxLength={128}
                autoComplete={register ? "new-password" : "current-password"}
                required
                placeholder="En az 12 karakter"
              />
            </Field>
            {error && (
              <p className="form-error" role="alert">
                {error}
              </p>
            )}
            <button className="btn full" disabled={busy}>
              {busy
                ? "İşleniyor…"
                : register
                  ? "Çalışma alanı oluştur"
                  : "Giriş yap"}
            </button>
          </form>
          <button
            className="text-button"
            onClick={() => {
              setRegister(!register);
              setError("");
            }}
          >
            {register
              ? "Zaten hesabınız var mı? Giriş yapın"
              : "Yeni misiniz? Hesap oluşturun"}
          </button>
          <div className="auth-note">
            <CircleHelp size={17} />
            <span>
              Bu kurulum yerel kullanım içindir. Canlı yapay zekâ yalnızca siz
              yapılandırdığınızda çalışır.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
function Field({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
    </label>
  );
}
function Stat({ label, value, note, icon: Icon, color }: any) {
  return (
    <section className="stat card">
      <div className="stat-top">
        <span>{label}</span>
        <span className={"stat-icon " + color}>
          <Icon size={19} />
        </span>
      </div>
      <strong>{value}</strong>
      <small>{note}</small>
    </section>
  );
}
function CardTitle({ title, sub, action, onAction }: any) {
  return (
    <div className="card-title">
      <div>
        <h2>{title}</h2>
        {sub && <p>{sub}</p>}
      </div>
      {action && (
        <button className="text-button" onClick={onAction}>
          {action}
          <ChevronRight size={15} />
        </button>
      )}
    </div>
  );
}
function Empty({ text, sub, action, label }: any) {
  return (
    <div className="empty">
      <div className="empty-icon">
        <Radar size={30} />
      </div>
      <h3>{text}</h3>
      <p>{sub}</p>
      {action && (
        <button className="btn secondary" onClick={action}>
          {label}
        </button>
      )}
    </div>
  );
}
function Score({ value }: { value: number | null }) {
  return (
    <span
      className={
        "score " +
        (value === null
          ? "unknown"
          : value >= 70
            ? "high"
            : value >= 50
              ? "medium"
              : "low")
      }
    >
      {value === null ? "Ölçülmedi" : value + " / 100"}
    </span>
  );
}
function BusinessTable({
  businesses,
  onOpen,
}: {
  businesses: B[];
  onOpen: (id: string) => void;
}) {
  return !businesses.length ? (
    <Empty
      text="Fırsat alanınız henüz boş"
      sub="Tarama yapın veya kendi işletme listenizi ekleyin. Bu alanda örnek veriler gerçek kayıt gibi gösterilmez."
    />
  ) : (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>İşletme</th>
            <th>Dijital durum</th>
            <th>Öncelik puanı</th>
            <th>CRM aşaması</th>
            <th aria-label="İşlemler" />
          </tr>
        </thead>
        <tbody>
          {businesses.map((b) => (
            <tr key={b.id}>
              <td>
                <button className="business-link" onClick={() => onOpen(b.id)}>
                  <span className="business-avatar">{b.name.slice(0, 1)}</span>
                  <span>
                    <b>{b.name}</b>
                    <small>
                      {b.category} · {b.data.address || "Konum doğrulanmadı"}
                    </small>
                  </span>
                </button>
              </td>
              <td>
                <span
                  className={
                    "status " +
                    (b.data.website_status === "absent"
                      ? "warning"
                      : b.data.website
                        ? "success"
                        : "neutral")
                  }
                >
                  {b.data.website_status === "absent"
                    ? "Web sitesi yok"
                    : b.data.website
                      ? "Web sitesi kayıtlı"
                      : "Doğrulama bekliyor"}
                </span>
              </td>
              <td>
                <Score value={b.score} />
              </td>
              <td>
                <span className="stage-pill">{b.stage}</span>
              </td>
              <td>
                <button
                  className="icon"
                  aria-label={b.name + " detayları"}
                  onClick={() => onOpen(b.id)}
                >
                  <ArrowUpRight size={18} />
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Modal({ title, onClose, children, wide = false }: any) {
  return (
    <div
      className="modal-overlay"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <section
        className={"modal " + (wide ? "wide" : "")}
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        <div className="modal-title">
          <h2>{title}</h2>
          <button className="icon" aria-label="Kapat" onClick={onClose}>
            <X size={20} />
          </button>
        </div>
        {children}
      </section>
    </div>
  );
}

function BusinessForm({ meta, business, onSave }: any) {
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  return (
    <form
      className="padded"
      onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true);
        setError("");
        const fd = new FormData(e.currentTarget);
        const data: any = Object.fromEntries(fd);
        data.tags = String(data.tags || "")
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean);
        data.website = data.website || null;
        if (data.posts !== "")
          data.social_metrics = {
            posts_last_30_days: Number(data.posts),
            source: data.social_source || "manual",
          };
        else data.social_metrics = null;
        delete data.posts;
        delete data.social_source;
        try {
          await onSave(data);
        } catch (e: any) {
          setError(e.message);
        } finally {
          setBusy(false);
        }
      }}
    >
      <div className="form-grid">
        <Field label="İşletme adı">
          <input
            name="name"
            defaultValue={business?.name}
            required
            minLength={2}
          />
        </Field>
        <Field label="Kategori">
          <select
            name="category"
            defaultValue={business?.category || "Restoran"}
          >
            {[
              ...new Set([
                ...meta.categories,
                ...(business ? [business.category] : []),
              ]),
            ].map((v: any) => (
              <option key={v}>{v}</option>
            ))}
          </select>
        </Field>
        <Field label="Adres">
          <input name="address" defaultValue={business?.data.address} />
        </Field>
        <Field label="Web sitesi">
          <input
            name="website"
            type="url"
            defaultValue={business?.data.website}
            placeholder="https://…"
          />
        </Field>
        <Field label="Web sitesi doğrulaması">
          <select
            name="website_status"
            defaultValue={business?.data.website_status || "unknown"}
          >
            <option value="unknown">Bilinmiyor</option>
            <option value="present">Web sitesi mevcut</option>
            <option value="absent">Web sitesi yokluğunu doğruladım</option>
          </select>
        </Field>
        <Field label="Kurumsal e-posta">
          <input
            name="email"
            type="email"
            defaultValue={business?.data.email}
          />
        </Field>
        <Field label="Kurumsal telefon">
          <input name="phone" defaultValue={business?.data.phone} />
        </Field>
        <Field label="Instagram bağlantısı">
          <input name="instagram" defaultValue={business?.data.instagram} />
        </Field>
        <Field label="Etiketler (virgülle)">
          <input name="tags" defaultValue={business?.data.tags?.join(", ")} />
        </Field>
        <Field label="Sorumlu">
          <input name="assigned_to" defaultValue={business?.data.assigned_to} />
        </Field>
        <Field label="Takip tarihi">
          <input
            name="follow_up"
            type="date"
            defaultValue={business?.data.follow_up}
          />
        </Field>
        <Field label="Son 30 gün paylaşım (erişebildiyseniz)">
          <input
            name="posts"
            type="number"
            min="0"
            max="10000"
            defaultValue={business?.data.social_metrics?.posts_last_30_days}
          />
        </Field>
        <Field label="Sosyal medya verisi kaynağı">
          <input
            name="social_source"
            defaultValue={business?.data.social_metrics?.source}
            placeholder="Profil URL'si / yetkili hesap raporu"
          />
        </Field>
        <Field label="Bilgi kaynağı">
          <input
            name="source"
            defaultValue={business?.data.source || "manual"}
          />
        </Field>
      </div>
      <p className="muted small-text">
        Manuel bilgiler kullanıcı beyanı olarak saklanır. E-posta MX doğrulaması
        bu sürümde yapılmaz.
      </p>
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      <button className="btn" disabled={busy}>
        {busy ? "Kaydediliyor…" : "İşletmeyi kaydet"}
      </button>
    </form>
  );
}

function Discovery({ meta, run, onStart }: any) {
  const [estimate, setEstimate] = useState<any>(null),
    [params, setParams] = useState<any>(null);
  return (
    <section className="card">
      <CardTitle
        title="Yeni işletmeler keşfedin"
        sub="OpenStreetMap verileriyle anahtarsız coğrafi keşif"
      />
      <form
        className="padded"
        onSubmit={async (e) => {
          e.preventDefault();
          const fd = new FormData(e.currentTarget);
          const p = {
            latitude: Number(fd.get("latitude")),
            longitude: Number(fd.get("longitude")),
            radius_km: Number(fd.get("radius_km")),
            limit: Number(fd.get("limit")),
            categories: fd.getAll("categories"),
            keyword: fd.get("keyword"),
            website_filter: fd.get("website_filter"),
          };
          await run(async () => {
            setParams(p);
            setEstimate(await api("/discovery/estimate", "POST", p));
          }, "Sorgu maliyeti hesaplandı");
        }}
      >
        <div className="form-grid">
          <Field label="Merkez enlem">
            <input
              name="latitude"
              type="number"
              step="any"
              min="-90"
              max="90"
              defaultValue="41.043"
              required
            />
          </Field>
          <Field label="Merkez boylam">
            <input
              name="longitude"
              type="number"
              step="any"
              min="-180"
              max="180"
              defaultValue="29.009"
              required
            />
          </Field>
          <Field label="Yarıçap (km)">
            <input
              name="radius_km"
              type="number"
              min="1"
              max="100"
              defaultValue="3"
              required
            />
          </Field>
          <Field label="En fazla işletme">
            <input
              name="limit"
              type="number"
              min="1"
              max="500"
              defaultValue="30"
              required
            />
          </Field>
        </div>
        <Field label="Sektörler (birden fazla seçilebilir)">
          <select
            name="categories"
            multiple
            defaultValue={["Restoran"]}
            required
            size={5}
          >
            {meta.categories.map((c: string) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </Field>
        <Field label="İşletme adı anahtar kelimesi">
          <input name="keyword" placeholder="İsteğe bağlı" />
        </Field>
        <Field label="OSM web sitesi alanı">
          <select name="website_filter">
            <option value="all">Tüm kayıtlar</option>
            <option value="present">Site bağlantısı olanlar</option>
            <option value="unlisted">Site bağlantısı listelenmeyenler</option>
          </select>
        </Field>
        <button className="btn full" type="submit">
          <Search size={16} />
          Maliyeti ve kapsamı incele
        </button>
      </form>
      {estimate && (
        <div className="estimate">
          <h3>API tahmini: $0</h3>
          <p>{estimate.warning}</p>
          <p>
            En fazla {estimate.max_records} kayıt · 1 sorgu · Sonuç garantisi
            yok
          </p>
          <button
            className="btn"
            onClick={() =>
              run(async () => {
                await api("/discovery", "POST", params);
                setEstimate(null);
                onStart();
              }, "Tarama başlatıldı")
            }
          >
            <Radar size={17} />
            Taramayı başlat
          </button>
        </div>
      )}
    </section>
  );
}
function JobList({
  jobs,
  action,
}: {
  jobs: Job[];
  action: (id: string, action: string) => void;
}) {
  if (!jobs.length)
    return (
      <Empty
        text="Henüz görev yok"
        sub="Taramalar ve analizler burada takip edilir."
      />
    );
  return (
    <div className="job-list">
      {jobs.map((j) => (
        <div className="job" key={j.id}>
          <div>
            <b>
              {j.kind === "discovery"
                ? "İşletme keşfi"
                : "Web ve fırsat analizi"}
            </b>
            <span className="stage-pill">
              {
                (
                  {
                    queued: "Kuyrukta",
                    running: "Çalışıyor",
                    completed: "Tamamlandı",
                    failed: "Başarısız",
                    cancelled: "Durduruldu",
                  } as any
                )[j.status]
              }
            </span>
          </div>
          <small>
            {date(j.created)} · Deneme {j.attempts}
          </small>
          <div className="track">
            <i style={{ width: j.progress + "%" }} />
          </div>
          {j.result.error && <p className="form-error">{j.result.error}</p>}
          {j.result.created !== undefined && (
            <p>
              {j.result.created} yeni · {j.result.duplicates} mükerrer
              <br />
              <small>{j.result.coverage}</small>
            </p>
          )}
          <div className="button-row">
            {["queued", "running"].includes(j.status) && (
              <button
                className="btn secondary"
                onClick={() => action(j.id, "cancel")}
              >
                Durdur
              </button>
            )}
            {j.status === "failed" && j.attempts < 3 && (
              <button
                className="btn secondary"
                onClick={() => action(j.id, "retry")}
              >
                Yeniden dene
              </button>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
function MapView({
  businesses,
  onOpen,
}: {
  businesses: B[];
  onOpen: (id: string) => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    const map = L.map(ref.current).setView([41.043, 29.009], 12);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution:
        '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);
    const points: any[] = [];
    businesses.forEach((b) => {
      if (b.data.latitude != null && b.data.longitude != null) {
        const circle = L.circleMarker([b.data.latitude, b.data.longitude], {
          radius: 9,
          color: b.score !== null && b.score >= 70 ? "#db7c34" : "#4263eb",
          fillOpacity: 0.8,
        }).addTo(map);
        const button = document.createElement("button");
        button.textContent = b.name;
        button.onclick = () => onOpen(b.id);
        circle.bindPopup(button);
        points.push([b.data.latitude, b.data.longitude]);
      }
    });
    if (points.length)
      map.fitBounds(L.latLngBounds(points), { maxZoom: 14, padding: [30, 30] });
    return () => {
      map.remove();
    };
  }, [businesses, onOpen]);
  return <div className="map" ref={ref} />;
}

function Detail({
  business: b,
  meta,
  settings,
  onClose,
  onRefresh,
  refresh,
  notify,
}: any) {
  const [tab, setTab] = useState("summary"),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const records: R[] = b.records || [];
  const score = records.find((r) => r.kind === "lead_score");
  const audit = records.find((r) => r.kind === "website_audit");
  const action = async (path: string, body: any = {}) => {
    setBusy(true);
    setError("");
    try {
      const result = await api(`/businesses/${b.id}/${path}`, "POST", body);
      await onRefresh();
      await refresh();
      notify(path === "audit" ? "Analiz kuyruğa alındı" : "Kaydedildi");
      return result;
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal title={b.name} onClose={onClose} wide>
      <div className="detail-meta">
        <span>
          {b.category} · {b.data.address || "Konum doğrulanmadı"}
        </span>
        <Score value={b.score} />
        <span className="stage-pill">{b.stage}</span>
      </div>
      <div className="tabs">
        {[
          ["summary", "Genel bilgiler"],
          ["audit", "Web analizi"],
          ["social", "Sosyal medya"],
          ["opportunities", "Satış fırsatları"],
          ["demos", "Web sitesi stüdyosu"],
          ["messages", "Mesajlar"],
          ["proposals", "Teklifler"],
          ["crm", "CRM ve notlar"],
          ["history", "Geçmiş"],
        ].map(([id, label]) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={tab === id ? "active" : ""}
          >
            {label}
          </button>
        ))}
      </div>
      <div className="padded detail-body">
        {error && (
          <p className="alert error" role="alert">
            {error}
          </p>
        )}
        {busy && <p role="status">İşleniyor…</p>}
        {tab === "summary" && (
          <>
            <div className="button-row">
              <button
                className="btn"
                disabled={busy}
                onClick={() => action("audit")}
              >
                <Activity size={17} />
                Analiz et ve puanla
              </button>
              <button className="btn secondary" onClick={() => setTab("demos")}>
                <WandSparkles size={17} />
                Otomatik web sitesi oluştur
              </button>
            </div>
            <div className="detail-callout">
              <h3>Bu işletmeye ne satabiliriz?</h3>
              {score?.data.recommendations?.length ? (
                score.data.recommendations.map((r: any, i: number) => (
                  <div key={i}>
                    <b>{r.service}</b>
                    <p>{r.reason}</p>
                    <small>Kaynak: {r.source}</small>
                  </div>
                ))
              ) : (
                <p>
                  Kanıta dayalı öneri henüz yok. İşletme bilgilerini doğrulayın
                  ve analiz başlatın.
                </p>
              )}
              {score && (
                <small>
                  Veri kapsamı: %{score.data.coverage} · {score.data.disclaimer}
                </small>
              )}
            </div>
            <h3>Bilgileri doğrula ve düzenle</h3>
            <BusinessForm
              meta={meta}
              business={b}
              onSave={async (data: any) => {
                await api("/businesses/" + b.id, "PUT", data);
                await onRefresh();
                await refresh();
                notify("Bilgiler güncellendi; yeniden analiz edebilirsiniz");
              }}
            />
          </>
        )}
        {tab === "audit" && (
          <>
            {audit ? (
              <>
                <div className="score-summary">
                  <strong>
                    {audit.data.score}
                    <small>/100</small>
                  </strong>
                  <p>
                    {audit.data.method}
                    <br />
                    Ölçüm: {date(audit.data.measured_at)}
                  </p>
                </div>
                {audit.data.findings.map((f: any, i: number) => (
                  <div className="finding" key={i}>
                    <span className="status warning">
                      {f.severity === "high" ? "Yüksek" : "Orta"}
                    </span>
                    <h3>{f.problem}</h3>
                    <p>
                      <b>Kanıt:</b> {f.evidence}
                    </p>
                    <p>{f.impact}</p>
                    <small>{f.source}</small>
                  </div>
                ))}
                <div className="alert info">
                  Ölçülmeyen alanlar: {audit.data.unavailable.join(", ")}
                </div>
              </>
            ) : (
              <Empty
                text="Henüz web analizi yok"
                sub="Web sitesi bağlantısını kaydedin ve analiz başlatın."
                action={() => action("audit")}
                label="Analiz et"
              />
            )}
          </>
        )}
        {tab === "social" && (
          <>
            <h3>Kaynaklı manuel sosyal medya verisi</h3>
            <p>
              Son 30 gün paylaşım sayısı:{" "}
              <b>
                {b.data.social_metrics?.posts_last_30_days ?? "Erişilemedi"}
              </b>
            </p>
            <p>Kaynak: {b.data.social_metrics?.source || "Erişilemedi"}</p>
            <p>
              Sosyal içerik sıklığı puanı:{" "}
              {score?.data.social_score ?? "Ölçülmedi"}
            </p>
            <div className="alert info">
              Bu puan yalnızca 12 paylaşım/ay referansına göre içerik sıklığını
              ölçer. Etkileşim veya görsel kalite ölçümü değildir. Instagram
              erişim kısıtlamaları aşılmaz.
            </div>
            <button className="btn secondary" onClick={() => setTab("summary")}>
              Manuel veri gir
            </button>
          </>
        )}
        {tab === "opportunities" && (
          <>
            <h3>Kanıta dayalı hizmet önerileri</h3>
            {score ? (
              <>
                <p>
                  Veri kapsamı %{score.data.coverage}. Eksik veriler kötü
                  performans sayılmadı.
                </p>
                {score.data.recommendations.map((r: any, i: number) => (
                  <div className="finding" key={i}>
                    <h3>{r.service}</h3>
                    <p>{r.reason}</p>
                    <small>Kaynak: {r.source}</small>
                    <p>
                      Ajans katalog başlangıcı:{" "}
                      {money(
                        r.price_key === "social"
                          ? settings.social_price
                          : settings.website_price,
                      )}{" "}
                      · piyasa tahmini değildir
                    </p>
                  </div>
                ))}
              </>
            ) : (
              <p>Önce analiz çalıştırın.</p>
            )}
            <button
              className="btn secondary"
              disabled={busy || settings.provider === "rules"}
              onClick={() => action("strategy")}
            >
              <Sparkles size={16} />
              AI stratejisi üret ({settings.provider})
            </button>
            <p className="muted small-text">
              AI çıktıları insan incelemesi gerektirir; yeni ölçüm yerine
              geçmez.
            </p>
            {records
              .filter((r) => r.kind === "ai_strategy")
              .map((r) => (
                <div className="finding" key={r.id}>
                  <p>{r.data.summary}</p>
                  <ul>
                    {r.data.suggestions.map((s: string, i: number) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                  <small>
                    İnceleme gerekli · {r.data.provider} · {r.data.tokens} token
                  </small>
                </div>
              ))}
          </>
        )}
        {tab === "demos" && (
          <>
            <h3>İşletmeye özel çalışan HTML sitesi</h3>
            <p>
              Her kaydetme yeni sürüm üretir. Önizleme yalnızca oturumunuzda
              açılır; dışarı yayınlanmaz.
            </p>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                action(
                  "demos",
                  Object.fromEntries(new FormData(e.currentTarget)),
                );
              }}
            >
              <div className="form-grid">
                <Field label="Ana başlık">
                  <input name="title" defaultValue={b.name} required />
                </Field>
                <Field label="Marka rengi">
                  <input type="color" name="color" defaultValue="#245b47" />
                </Field>
              </div>
              <Field label="Açıklama (yalnızca doğrulanmış bilgiler)">
                <textarea
                  name="description"
                  rows={3}
                  defaultValue="İşletme onayını bekleyen tasarım önizlemesi."
                />
              </Field>
              <button className="btn" disabled={busy}>
                <WandSparkles size={17} />
                Yeni site sürümü oluştur
              </button>
            </form>
            <div className="record-grid">
              {records
                .filter((r) => r.kind === "website_version")
                .map((r) => (
                  <RecordCard key={r.id} record={r} />
                ))}
            </div>
          </>
        )}
        {tab === "messages" && (
          <>
            <div className="alert info">
              Yalnızca taslak hazırlanır. Bu sürümden e-posta veya DM
              gönderilmez.
            </div>
            <div className="button-row">
              {["email", "whatsapp", "instagram", "phone"].map((channel) => (
                <button
                  className="btn secondary"
                  key={channel}
                  disabled={busy || b.suppressed}
                  onClick={() => action("messages", { channel })}
                >
                  {channel} taslağı
                </button>
              ))}
            </div>
            {b.suppressed && (
              <p className="form-error">İletişim reddi kayıtlı.</p>
            )}
            {records
              .filter((r) => r.kind === "outreach_message")
              .map((r) => (
                <div className="finding" key={r.id}>
                  <b>{r.data.channel} · TASLAK</b>
                  <pre>{r.data.text}</pre>
                  <button
                    className="btn secondary"
                    onClick={() =>
                      navigator.clipboard
                        .writeText(r.data.text)
                        .then(() => notify("Taslak kopyalandı"))
                        .catch(() =>
                          setError(
                            "Panoya erişilemedi; metni seçerek kopyalayabilirsiniz.",
                          ),
                        )
                    }
                  >
                    Metni kopyala
                  </button>
                </div>
              ))}
          </>
        )}
        {tab === "proposals" && (
          <>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const fd = Object.fromEntries(new FormData(e.currentTarget));
                action("proposals", {
                  ...fd,
                  setup_price: Number(fd.setup_price),
                  monthly_price: Number(fd.monthly_price),
                  delivery_days: Number(fd.delivery_days),
                });
              }}
            >
              <div className="form-grid">
                <Field label="Paket">
                  <select name="package">
                    <option>Başlangıç</option>
                    <option>Profesyonel</option>
                    <option>Premium</option>
                  </select>
                </Field>
                <Field label="Kurulum bedeli (TRY)">
                  <input
                    name="setup_price"
                    type="number"
                    min="0"
                    defaultValue={settings.website_price}
                    required
                  />
                </Field>
                <Field label="Aylık bedel (TRY)">
                  <input
                    name="monthly_price"
                    type="number"
                    min="0"
                    defaultValue="0"
                    required
                  />
                </Field>
                <Field label="Teslim süresi (gün)">
                  <input
                    name="delivery_days"
                    type="number"
                    min="1"
                    max="365"
                    defaultValue="21"
                    required
                  />
                </Field>
              </div>
              <Field label="Hizmet kapsamı">
                <textarea
                  name="scope"
                  required
                  minLength={5}
                  rows={4}
                  placeholder="Doğrulanmış ihtiyaçlar, teslimatlar, ödeme planı, hariç tutulan işler…"
                />
              </Field>
              <button className="btn" disabled={busy}>
                Teklif sürümü kaydet
              </button>
            </form>
            {records
              .filter((r) => r.kind === "proposal")
              .map((r) => (
                <RecordCard key={r.id} record={r} business={b} />
              ))}
          </>
        )}
        {tab === "crm" && (
          <>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const fd = new FormData(e.currentTarget);
                action("stage", {
                  stage: fd.get("stage"),
                  value:
                    fd.get("value") !== "" ? Number(fd.get("value")) : null,
                  note: fd.get("note"),
                });
              }}
            >
              <div className="form-grid">
                <Field label="Satış aşaması">
                  <select name="stage" defaultValue={b.stage}>
                    {meta.stages.map((s: string) => (
                      <option key={s}>{s}</option>
                    ))}
                  </select>
                </Field>
                <Field label="Teklif / satış bedeli (TRY)">
                  <input
                    name="value"
                    type="number"
                    min="0"
                    defaultValue={b.data.deal_value}
                  />
                </Field>
              </div>
              <Field label="Görüşme veya sonuç notu">
                <textarea name="note" rows={3} />
              </Field>
              <button className="btn" disabled={busy}>
                CRM durumunu kaydet
              </button>
            </form>
            <hr />
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const form = e.currentTarget;
                action("notes", { text: new FormData(form).get("text") }).then(
                  () => form.reset(),
                );
              }}
            >
              <Field label="Yeni not">
                <textarea name="text" required rows={3} />
              </Field>
              <button className="btn secondary" disabled={busy}>
                Not ekle
              </button>
            </form>
            {records
              .filter((r) => ["note", "crm_activity"].includes(r.kind))
              .map((r) => (
                <div className="finding" key={r.id}>
                  <small>{date(r.created)}</small>
                  <p>{r.data.text || r.data.stage}</p>
                  <p>{r.data.note}</p>
                </div>
              ))}
          </>
        )}
        {tab === "history" && (
          <>
            {records.map((r) => (
              <div className="history-row" key={r.id}>
                <span>{r.kind}</span>
                <small>{date(r.created)}</small>
              </div>
            ))}
            <hr />
            <button
              className="btn danger"
              onClick={async () => {
                if (
                  !window.confirm(
                    "İşletme ve bağlı analiz, demo, teklif kayıtları kalıcı silinsin mi?",
                  )
                )
                  return;
                try {
                  await api("/businesses/" + b.id, "DELETE");
                  await refresh();
                  onClose();
                } catch (e: any) {
                  setError(e.message);
                }
              }}
            >
              İşletme ve bağlı verileri sil
            </button>
          </>
        )}
      </div>
    </Modal>
  );
}

function RecordCard({ record: r, business, onOpen }: any) {
  return (
    <article className="record-card">
      <span className="category">
        {r.kind === "website_version"
          ? "SİTE DEMOSU"
          : r.kind === "proposal"
            ? "TEKLİF • v" + r.data.version
            : "MESAJ TASLAĞI"}
      </span>
      <h3>{business?.name || r.data.config?.title || "İşletme çalışması"}</h3>
      <small>{date(r.created)}</small>
      {r.kind === "website_version" ? (
        <>
          <div
            className="site-mini"
            style={{ background: r.data.config.color }}
          >
            <span>{r.data.config.title || "Tasarım çalışması"}</span>
            <small>İŞLETME ONAYI BEKLENİYOR</small>
          </div>
          <div className="button-row">
            <a
              className="btn secondary"
              href={"/preview/" + r.id}
              target="_blank"
              rel="noreferrer"
            >
              Önizleme
            </a>
            <button
              className="btn secondary"
              onClick={() => {
                const url = URL.createObjectURL(
                  new Blob([r.data.html], { type: "text/html" }),
                );
                const a = document.createElement("a");
                a.href = url;
                a.download = "site-demo.html";
                a.click();
                setTimeout(() => URL.revokeObjectURL(url), 1000);
              }}
            >
              HTML indir
            </button>
          </div>
        </>
      ) : r.kind === "proposal" ? (
        <>
          <p>
            {r.data.package} · {money(r.data.setup_price)}
          </p>
          <p>
            Aylık {money(r.data.monthly_price)} · {r.data.delivery_days} gün
          </p>
          <p className="pre-wrap">{r.data.scope}</p>
          <p>Geçerlilik: {r.data.valid_until}</p>
          <button
            className="btn secondary"
            onClick={() => {
              const win = window.open("", "_blank");
              if (!win) return;
              win.document.title = (business?.name || "İşletme") + " - Teklif";
              const style = win.document.createElement("style");
              style.textContent =
                "body{font:16px/1.7 system-ui;max-width:800px;margin:60px auto;padding:30px}h1{font-size:32px}pre{white-space:pre-wrap;font:inherit}";
              win.document.head.appendChild(style);
              for (const [tag, text] of [
                ["h1", business?.name || "İşletme"],
                [
                  "p",
                  "Teklif • " + r.data.package + " • Sürüm " + r.data.version,
                ],
                ["pre", r.data.scope],
                [
                  "p",
                  "Kurulum: " +
                    money(r.data.setup_price) +
                    " / Aylık: " +
                    money(r.data.monthly_price),
                ],
                [
                  "p",
                  "Tahmini teslim: " +
                    r.data.delivery_days +
                    " gün. Geçerlilik: " +
                    r.data.valid_until,
                ],
                ["p", "Taslak teklif; işletme ve ajans onayı gereklidir."],
              ]) {
                const el = win.document.createElement(tag);
                el.textContent = text;
                win.document.body.appendChild(el);
              }
              setTimeout(() => win.print(), 250);
            }}
          >
            Yazdır / PDF olarak kaydet
          </button>
        </>
      ) : (
        <>
          <p>{r.data.channel} · Gönderilmedi</p>
          <pre>{r.data.text}</pre>
        </>
      )}
      {onOpen && (
        <button className="text-button" onClick={onOpen}>
          İşletme detayını aç
          <ChevronRight size={15} />
        </button>
      )}
    </article>
  );
}

function AutomationForm({ run, after }: any) {
  return (
    <section className="card">
      <CardTitle
        title="Zamanlanmış çalışma oluştur"
        sub="Sınırlı görev türleri, izlenebilir çalışma geçmişi"
      />
      <form
        className="padded"
        onSubmit={(e) => {
          e.preventDefault();
          const form = e.currentTarget;
          const fd = new FormData(form);
          run(async () => {
            await api("/automations", "POST", {
              name: fd.get("name"),
              interval_hours: Number(fd.get("interval_hours")),
              action: fd.get("action"),
              enabled: false,
            });
            await after();
            form.reset();
          }, "Otomasyon kapalı olarak oluşturuldu");
        }}
      >
        <Field label="Otomasyon adı">
          <input name="name" minLength={3} required />
        </Field>
        <Field label="Çalışma sıklığı (saat)">
          <input
            name="interval_hours"
            type="number"
            min="1"
            max="720"
            defaultValue="24"
            required
          />
        </Field>
        <Field label="İşlem">
          <select name="action">
            <option value="daily_report">Günlük fırsat raporu</option>
            <option value="discovery">
              Varsayılan Beşiktaş restoran keşfi (3 km / 30 kayıt)
            </option>
          </select>
        </Field>
        <div className="alert info">
          Keşif otomasyonu varsayılan bölgeyi kullanır. Özel bölgeyi /docs API
          ekranından tanımlayabilirsiniz. Mesaj gönderimi ve dış yayınlama
          yapılmaz.
        </div>
        <button className="btn">Otomasyon oluştur</button>
      </form>
    </section>
  );
}

function Settings({ user, integrations, run, onSaved, onImported }: any) {
  const [importText, setImportText] = useState("");
  return (
    <div className="two-column">
      <section className="card">
        <CardTitle
          title="Ajans ve sağlayıcı ayarları"
          sub="API anahtarları yalnızca sunucu ortam değişkeninde tutulur"
        />
        <form
          className="padded"
          onSubmit={(e) => {
            e.preventDefault();
            const fd = new FormData(e.currentTarget);
            const data: any = Object.fromEntries(fd);
            data.website_price = Number(data.website_price);
            data.social_price = Number(data.social_price);
            data.allow_public_overpass =
              fd.get("allow_public_overpass") === "on";
            data.ai_free_tier_confirmed =
              fd.get("ai_free_tier_confirmed") === "on";
            data.weights = {};
            for (const key of Object.keys(user.settings.weights)) {
              data.weights[key] = Number(fd.get("weight_" + key));
              delete data["weight_" + key];
            }
            run(async () => {
              await api("/settings", "PUT", data);
              await onSaved();
            }, "Ayarlar kaydedildi");
          }}
        >
          <Field label="Ürün adı">
            <input name="brand" defaultValue={user.settings.brand} required />
          </Field>
          <Field label="Ajans adı">
            <input name="agency" defaultValue={user.settings.agency} />
          </Field>
          <div className="form-grid">
            <Field label="Ajans e-posta">
              <input
                name="email"
                type="email"
                defaultValue={user.settings.email}
              />
            </Field>
            <Field label="Telefon">
              <input name="phone" defaultValue={user.settings.phone} />
            </Field>
            <Field label="Web sitesi başlangıç bedeli (TRY)">
              <input
                name="website_price"
                type="number"
                min="0"
                defaultValue={user.settings.website_price}
              />
            </Field>
            <Field label="Sosyal medya aylık bedeli (TRY)">
              <input
                name="social_price"
                type="number"
                min="0"
                defaultValue={user.settings.social_price}
              />
            </Field>
          </div>
          <Field label="AI sağlayıcısı">
            <select name="provider" defaultValue={user.settings.provider}>
              <option value="rules">
                Kurallı analiz · API anahtarı gerekmez
              </option>
              <option value="gemini">
                Gemini · ücretsiz katman hesabı gerekli
              </option>
              <option value="ollama">Ollama · yerel model gerekli</option>
            </select>
          </Field>
          <label className="checkbox">
            <input
              type="checkbox"
              name="ai_free_tier_confirmed"
              defaultChecked={user.settings.ai_free_tier_confirmed}
            />
            Gemini projemde faturalandırma kapalı; ücretsiz model erişimini AI
            Studio'da doğruladım.
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              name="allow_public_overpass"
              defaultChecked={user.settings.allow_public_overpass}
            />
            Paylaşımlı Overpass kullanımını yalnızca düşük hacimli yerel çalışma
            için etkinleştiriyorum. Üretim SaaS için kendi sunucumu
            kullanacağım.
          </label>
          <h3>Öncelik puanı ağırlıkları (toplam 100)</h3>
          <div className="form-grid">
            {Object.entries(user.settings.weights).map(([k, v]: any) => (
              <Field
                key={k}
                label={
                  (
                    {
                      website: "Web sitesi ihtiyacı",
                      social: "Sosyal medya ihtiyacı",
                      fit: "Hizmet uygunluğu",
                      contact: "İletişim",
                      growth: "Büyüme potansiyeli",
                      competitor: "Rakip eksikliği",
                    } as any
                  )[k]
                }
              >
                <input
                  name={"weight_" + k}
                  type="number"
                  min="0"
                  max="100"
                  step="any"
                  defaultValue={v}
                />
              </Field>
            ))}
          </div>
          <button className="btn">Ayarları kaydet</button>
        </form>
      </section>
      <div>
        <section className="card">
          <CardTitle
            title="Entegrasyonların gerçek durumu"
            sub="Yapılandırılmış olması, canlı doğrulandığı anlamına gelmez"
          />
          {integrations.map((i: any) => (
            <div className="integration" key={i.name}>
              <div>
                <b>{i.name}</b>
                <span
                  className={
                    "status " +
                    (i.status === "implemented" ? "success" : "neutral")
                  }
                >
                  {
                    (
                      {
                        implemented: "Kod hazır",
                        configured: "Anahtar tanımlı",
                        key_required: "Anahtar gerekli",
                        local_install_required: "Yerel kurulum gerekli",
                        not_implemented: "Bu sürümde yok",
                      } as any
                    )[i.status]
                  }
                </span>
              </div>
              <p>{i.note}</p>
            </div>
          ))}
        </section>
        <section className="card import-card">
          <CardTitle
            title="CSV ile içe aktar"
            sub="name,category,address,website,email,phone,source sütunları"
          />
          <div className="padded">
            <input
              type="file"
              accept=".csv,text/csv"
              aria-label="CSV dosyası seç"
              onChange={async (e) => {
                const file = e.target.files?.[0];
                if (file) setImportText(await file.text());
              }}
            />
            <Field label="CSV içeriği">
              <textarea
                rows={5}
                value={importText}
                onChange={(e) => setImportText(e.target.value)}
                placeholder={
                  "name,category,address\nÖrnek İşletme,Restoran,İstanbul"
                }
              />
            </Field>
            <button
              className="btn secondary"
              disabled={!importText.trim()}
              onClick={() =>
                run(async () => {
                  const result = await api("/import", "POST", {
                    csv_text: importText,
                  });
                  await onImported();
                  setImportText("");
                  if (!result.created && result.duplicates)
                    throw new Error(
                      "Tüm kayıtlar zaten mevcut; yeni işletme eklenmedi.",
                    );
                }, "CSV işlendi")
              }
            >
              CSV içe aktar
            </button>
          </div>
        </section>
      </div>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
