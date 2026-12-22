/* Egypt Jobs Index — reads data/jobs.json and renders the board. No framework, no build. */

(function () {
  "use strict";

  var PAGE_SIZE = 48;
  var DATA_URL = "data/jobs.json";

  var state = {
    jobs: [],
    meta: null,
    lang: localStorage.getItem("eji-lang") === "en" ? "en" : "ar",
    search: "",
    city: "",
    category: "",
    seniority: "",
    source: "",
    arrangement: "",
    sort: "newest",
    page: 1
  };

  // ------------------------------------------------------------------ labels

  var CITY_LABELS = {
    cairo: ["Cairo", "القاهرة"],
    giza: ["Giza", "الجيزة"],
    alexandria: ["Alexandria", "الإسكندرية"],
    sharqia: ["Sharqia", "الشرقية"],
    dakahlia: ["Dakahlia", "الدقهلية"],
    gharbia: ["Gharbia", "الغربية"],
    monufia: ["Monufia", "المنوفية"],
    qalyubia: ["Qalyubia", "القليوبية"],
    "port said": ["Port Said", "بورسعيد"],
    suez: ["Suez", "السويس"],
    ismailia: ["Ismailia", "الإسماعيلية"],
    damietta: ["Damietta", "دمياط"],
    "kafr el sheikh": ["Kafr El Sheikh", "كفر الشيخ"],
    beheira: ["Beheira", "البحيرة"],
    fayoum: ["Fayoum", "الفيوم"],
    "beni suef": ["Beni Suef", "بني سويف"],
    minya: ["Minya", "المنيا"],
    assiut: ["Assiut", "أسيوط"],
    sohag: ["Sohag", "سوهاج"],
    qena: ["Qena", "قنا"],
    luxor: ["Luxor", "الأقصر"],
    aswan: ["Aswan", "أسوان"],
    "red sea": ["Red Sea", "البحر الأحمر"],
    matrouh: ["Matrouh", "مطروح"],
    "new valley": ["New Valley", "الوادي الجديد"],
    remote: ["Remote", "عن بعد"],
    other: ["Egypt", "مصر"]
  };

  var CATEGORY_LABELS = {
    data: ["Data & Analytics", "بيانات وتحليل"],
    software: ["Software", "برمجة وتطوير"],
    design: ["Design", "تصميم"],
    product: ["Product", "إدارة منتج"],
    marketing: ["Marketing", "تسويق"],
    sales: ["Sales & BD", "مبيعات وتطوير أعمال"],
    finance: ["Finance", "مالية ومحاسبة"],
    hr: ["HR", "موارد بشرية"],
    support: ["Support", "دعم وخدمة عملاء"],
    engineering: ["Engineering", "هندسة"],
    operations: ["Operations", "عمليات ولوجستيات"],
    other: ["Other", "أخرى"]
  };

  var SENIORITY_LABELS = {
    intern: ["Internship", "تدريب"],
    junior: ["Junior", "مبتدئ"],
    mid: ["Mid level", "متوسط"],
    senior: ["Senior", "خبير"],
    lead: ["Lead / Manager", "قيادي"],
    unknown: ["", ""]
  };

  var EMPLOYMENT_LABELS = {
    "full-time": ["Full time", "دوام كامل"],
    "part-time": ["Part time", "دوام جزئي"],
    contract: ["Contract", "عقد"],
    internship: ["Internship", "تدريب"],
    unknown: ["", ""]
  };

  var ARRANGEMENT_LABELS = {
    onsite: ["On-site", "حضوري"],
    hybrid: ["Hybrid", "هجين"],
    remote: ["Remote", "عن بعد"]
  };

  var TEXT = {
    ar: {
      brand: "فهرس وظائف مصر",
      brandSub: "Egypt Jobs Index",
      eyebrow: "بيانات مجمّعة من إعلانات الوظائف العامة",
      heroTitle: "كل وظائف مصر في صفحة واحدة",
      heroSub: "إعلانات مجمّعة تلقائياً كل يوم من Indeed وGlassdoor وAmazon وtalabat وغيرها، مع فلترة حسب المدينة والتخصص والمستوى، ولينك مباشر لكل إعلان أصلي.",
      searchPlaceholder: "ابحث بالمسمى الوظيفي أو الشركة أو المهارة…",
      statTotal: "إعلان",
      statNew: "جديد اليوم",
      statSources: "مصدر شغّال",
      statUpdated: "آخر تحديث",
      filterCity: "المدينة",
      filterCategory: "التخصص",
      filterSeniority: "المستوى",
      filterSource: "المصدر",
      filterSort: "الترتيب",
      sortNewest: "الأحدث",
      sortOldest: "الأقدم",
      sortCompany: "الشركة",
      all: "الكل",
      reset: "مسح الفلاتر",
      arrAll: "الكل",
      arrOnsite: "حضوري",
      arrHybrid: "هجين",
      arrRemote: "عن بعد",
      emptyTitle: "مفيش نتائج بالفلاتر دي",
      loadMore: "عرض المزيد",
      sourcesTitle: "المصادر",
      sourcesSub: "عدد الإعلانات المسحوبة من كل مصدر في آخر تحديث، وحالة الاتصال.",
      thSource: "المصدر",
      thCount: "إعلانات",
      thStatus: "الحالة",
      aboutTitle: "إزاي الصفحة دي بتشتغل",
      aboutHowTitle: "التجميع",
      aboutHow: "سكريبت بايثون بيشتغل كل يوم عبر GitHub Actions، بيسحب الإعلانات من المصادر، بيوحّد الحقول (المدينة، المستوى، المهارات، طريقة العمل) وبيحفظها في ملف JSON واحد. مفيش سيرفر شغال طول الوقت.",
      aboutWhatTitle: "اللي بيظهر",
      aboutWhat: "الإعلانات اللي بتظهر هي إعلانات الشركات نفسها على المصادر العامة. الصفحة دي بتجمّعها وبتنظّمها، والتقديم دايماً على الإعلان الأصلي.",
      aboutLimitTitle: "حدود البيانات",
      aboutLimit: "الأرقام دي بتتحسب على الإعلانات المتاحة في وقت التجميع، مش على سوق العمل كله. لو مصدر وقع، بيظهر بحالة فشل في جدول المصادر وبيفضل آخر إعلاناته في الصفحة.",
      footerBuilt: "صفحة مبنية بواسطة",
      footerNote: "البيانات ملك أصحابها. التقديم بيتم على الموقع الأصلي.",
      results: function (n) { return n + " وظيفة"; },
      resultsHint: function (shown, total) { return "بيعرض " + shown + " من " + total + " إعلان"; },
      updated: function (when) { return "آخر تحديث " + when; },
      applied: "التقديم",
      newBadge: "جديد",
      ok: "شغال",
      fail: "فشل",
      today: "النهاردة",
      yesterday: "أمس",
      daysAgo: function (n) { return "منذ " + n + " يوم"; },
      monthsAgo: function (n) { return "منذ " + n + " شهر"; },
      noData: "مش قادر أحمّل البيانات. لو فاتح الملف من غير سيرفر، شغّل python3 -m http.server في فولدر المشروع.",
      perSource: function (n) { return n + " إعلان"; }
    },
    en: {
      brand: "Egypt Jobs Index",
      brandSub: "فهرس وظائف مصر",
      eyebrow: "Aggregated from public job listings",
      heroTitle: "Every job in Egypt, on one page",
      heroSub: "Listings collected automatically every day from Indeed, Glassdoor, Amazon, talabat and more, with filters for city, field and level, and a direct link to every original ad.",
      searchPlaceholder: "Search a job title, company or skill…",
      statTotal: "Listings",
      statNew: "New today",
      statSources: "Live sources",
      statUpdated: "Last update",
      filterCity: "City",
      filterCategory: "Field",
      filterSeniority: "Level",
      filterSource: "Source",
      filterSort: "Sort",
      sortNewest: "Newest",
      sortOldest: "Oldest",
      sortCompany: "Company",
      all: "All",
      reset: "Clear filters",
      arrAll: "All",
      arrOnsite: "On-site",
      arrHybrid: "Hybrid",
      arrRemote: "Remote",
      emptyTitle: "Nothing matches these filters",
      loadMore: "Show more",
      sourcesTitle: "Sources",
      sourcesSub: "How many listings came from each source in the last run, and whether it answered.",
      thSource: "Source",
      thCount: "Listings",
      thStatus: "Status",
      aboutTitle: "How this page works",
      aboutHowTitle: "Collection",
      aboutHow: "A Python script runs every day on GitHub Actions, pulls listings from each source, normalises the fields (city, level, skills, work arrangement) and writes one JSON file. Nothing runs on a server.",
      aboutWhatTitle: "What you see",
      aboutWhat: "Every listing here belongs to the employer and is published on a public board. This page collects and organises them; applying always happens on the original ad.",
      aboutLimitTitle: "Limits",
      aboutLimit: "The numbers count the listings available when the script ran, not the whole labour market. If a source fails, it shows as failed in the table and its last listings stay on the page.",
      footerBuilt: "Built by",
      footerNote: "Listings belong to their owners. Applications happen on the original site.",
      results: function (n) { return n + " jobs"; },
      resultsHint: function (shown, total) { return "Showing " + shown + " of " + total + " listings"; },
      updated: function (when) { return "Updated " + when; },
      applied: "Apply",
      newBadge: "New",
      ok: "Live",
      fail: "Failed",
      today: "Today",
      yesterday: "Yesterday",
      daysAgo: function (n) { return n + " days ago"; },
      monthsAgo: function (n) { return n + " months ago"; },
      noData: "Could not load the data. If you opened the file directly, run python3 -m http.server in the project folder.",
      perSource: function (n) { return n + " listings"; }
    }
  };

  function t(key) {
    var table = TEXT[state.lang];
    return table[key] !== undefined ? table[key] : key;
  }

  function label(pair) {
    if (!pair) return "";
    return state.lang === "en" ? pair[0] : pair[1];
  }

  function cityLabel(key) { return label(CITY_LABELS[key] || [key, key]); }
  function categoryLabel(key) { return label(CATEGORY_LABELS[key] || [key, key]); }
  function seniorityLabel(key) { return label(SENIORITY_LABELS[key]); }
  function employmentLabel(key) { return label(EMPLOYMENT_LABELS[key]); }
  function arrangementLabel(key) { return label(ARRANGEMENT_LABELS[key]); }

  // ------------------------------------------------------------------ helpers

  var $ = function (id) { return document.getElementById(id); };

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  function safeUrl(value) {
    return typeof value === "string" && /^https?:\/\//i.test(value) ? value : null;
  }

  function number(value) {
    return new Intl.NumberFormat(state.lang === "ar" ? "ar-EG" : "en-GB").format(value || 0);
  }

  function todayISO() {
    var now = new Date();
    return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  }

  function relativeDate(iso) {
    if (!iso) return "";
    var posted = new Date(iso + "T00:00:00");
    if (isNaN(posted)) return "";
    var days = Math.floor((new Date(todayISO() + "T00:00:00") - posted) / 86400000);
    if (days <= 0) return t("today");
    if (days === 1) return t("yesterday");
    if (days < 30) return t("daysAgo")(days);
    return t("monthsAgo")(Math.max(1, Math.round(days / 30)));
  }

  function timeLabel(iso) {
    if (!iso) return "—";
    var date = new Date(iso);
    if (isNaN(date)) return "—";
    var options = { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" };
    return new Intl.DateTimeFormat(state.lang === "ar" ? "ar-EG" : "en-GB", options).format(date);
  }

  // ---------------------------------------------------------------- rendering

  function applyLanguage() {
    var html = document.documentElement;
    html.lang = state.lang;
    html.dir = state.lang === "ar" ? "rtl" : "ltr";
    document.querySelectorAll("[data-i18n]").forEach(function (node) {
      var value = t(node.getAttribute("data-i18n"));
      if (typeof value === "string") node.textContent = value;
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach(function (node) {
      var value = t(node.getAttribute("data-i18n-placeholder"));
      if (typeof value === "string") node.setAttribute("placeholder", value);
    });
    document.querySelector("[data-lang-label]").textContent = state.lang === "ar" ? "EN" : "ع";
    document.title = state.lang === "ar" ? "فهرس وظائف مصر — Egypt Jobs Index" : "Egypt Jobs Index — Every job in Egypt";
    document.querySelectorAll("option[data-i18n]").forEach(function (node) {
      var value = t(node.getAttribute("data-i18n"));
      if (typeof value === "string") node.textContent = value;
    });
    if (state.meta) {
      renderStats();
      renderSources();
      renderFilters(true);
      render();
    }
  }

  function renderStats() {
    var meta = state.meta;
    $("statTotal").textContent = number(meta.total);
    $("statNew").textContent = number(meta.new_today);
    var live = (meta.sources || []).filter(function (source) { return source.ok; }).length;
    $("statSources").textContent = number(live);
    $("statUpdated").textContent = timeLabel(meta.generated_at);
    var badge = $("updatedBadge");
    badge.textContent = t("updated")(timeLabel(meta.generated_at));
    badge.hidden = false;
  }

  function renderSources() {
    var body = $("sourceRows");
    body.innerHTML = "";
    (state.meta.sources || []).forEach(function (source) {
      var row = el("tr");
      row.appendChild(el("td", null, source.label || source.id));
      row.appendChild(el("td", "num", number(source.in_dataset !== undefined ? source.in_dataset : source.count)));
      var statusCell = el("td");
      var pill = el("span", "status " + (source.ok ? "ok" : "fail"), source.ok ? t("ok") : t("fail"));
      if (!source.ok && source.error) pill.title = source.error;
      statusCell.appendChild(pill);
      row.appendChild(statusCell);
      body.appendChild(row);
    });
  }

  function fillSelect(select, items, current) {
    var first = select.querySelector("option[value='']");
    select.innerHTML = "";
    select.appendChild(first || el("option", null, t("all")));
    items.forEach(function (item) {
      var option = el("option", null, item.label + " (" + number(item.count) + ")");
      option.value = item.value;
      select.appendChild(option);
    });
    select.value = current || "";
  }

  function countBy(jobs, key) {
    var counts = {};
    jobs.forEach(function (job) { counts[job[key]] = (counts[job[key]] || 0) + 1; });
    return counts;
  }

  function renderFilters(rebuild) {
    if (rebuild) {
      var cityCounts = countBy(state.jobs, "city");
      var cities = Object.keys(cityCounts)
        .filter(function (key) { return CITY_LABELS[key]; })
        .sort(function (a, b) { return cityCounts[b] - cityCounts[a]; })
        .map(function (key) { return { value: key, label: cityLabel(key), count: cityCounts[key] }; });
      fillSelect($("filterCity"), cities, state.city);

      var categoryCounts = countBy(state.jobs, "category");
      var categories = Object.keys(categoryCounts)
        .sort(function (a, b) { return categoryCounts[b] - categoryCounts[a]; })
        .map(function (key) { return { value: key, label: categoryLabel(key), count: categoryCounts[key] }; });
      fillSelect($("filterCategory"), categories, state.category);

      var seniorityCounts = countBy(state.jobs, "seniority");
      var levels = Object.keys(seniorityCounts)
        .filter(function (key) { return key !== "unknown" && SENIORITY_LABELS[key]; })
        .sort(function (a, b) { return seniorityCounts[b] - seniorityCounts[a]; })
        .map(function (key) { return { value: key, label: seniorityLabel(key), count: seniorityCounts[key] }; });
      fillSelect($("filterSeniority"), levels, state.seniority);

      var sourceCounts = countBy(state.jobs, "source");
      var sources = Object.keys(sourceCounts)
        .sort(function (a, b) { return sourceCounts[b] - sourceCounts[a]; })
        .map(function (key) {
          var found = (state.meta.sources || []).filter(function (s) { return s.id === key; })[0];
          return { value: key, label: found ? found.label : key, count: sourceCounts[key] };
        });
      fillSelect($("filterSource"), sources, state.source);
    }
  }

  function matches(job) {
    if (state.city && job.city !== state.city) return false;
    if (state.category && job.category !== state.category) return false;
    if (state.seniority && job.seniority !== state.seniority) return false;
    if (state.source && job.source !== state.source) return false;
    if (state.arrangement && job.arrangement !== state.arrangement) return false;
    if (!state.search) return true;
    var needle = state.search;
    var haystack = [job.title, job.company, (job.skills || []).join(" "), cityLabel(job.city), job.excerpt]
      .join(" ").toLowerCase();
    return haystack.indexOf(needle) !== -1;
  }

  function sorted(jobs) {
    var copy = jobs.slice();
    copy.sort(function (a, b) {
      if (state.sort === "company") return String(a.company).localeCompare(String(b.company), state.lang);
      if (state.sort === "oldest") return String(a.posted).localeCompare(String(b.posted));
      return String(b.posted).localeCompare(String(a.posted));
    });
    return copy;
  }

  function card(job) {
    var node = el("article", "card");

    var top = el("div", "card-top");
    var heading = el("h3");
    var link = safeUrl(job.url);
    if (link) {
      var anchor = el("a", null, job.title);
      anchor.href = link;
      anchor.target = "_blank";
      anchor.rel = rel;
      heading.appendChild(anchor);
    } else {
      heading.textContent = job.title;
    }
    top.appendChild(heading);
    node.appendChild(top);

    node.appendChild(el("p", "company", job.company));

    var badges = el("div", "badges");
    if (job.city) badges.appendChild(el("span", "badge city", cityLabel(job.city)));
    if (job.arrangement === "remote") badges.appendChild(el("span", "badge remote", arrangementLabel("remote")));
    else if (job.arrangement === "hybrid") badges.appendChild(el("span", "badge", arrangementLabel("hybrid")));
    if (job.seniority && job.seniority !== "unknown") badges.appendChild(el("span", "badge senior", seniorityLabel(job.seniority)));
    var employment = employmentLabel(job.employment);
    if (employment) badges.appendChild(el("span", "badge", employment));
    if (job.first_seen === todayISO()) badges.appendChild(el("span", "badge new", t("newBadge")));
    node.appendChild(badges);

    if (job.skills && job.skills.length) {
      var skills = el("div", "skills");
      job.skills.slice(0, 5).forEach(function (skill) { skills.appendChild(el("span", "skill", skill)); });
      node.appendChild(skills);
    }

    // Remote OK's API asks for a followed link back to the original ad.
    var rel = job.source === "remoteok" ? "noopener" : "noopener nofollow";

    var foot = el("div", "card-foot");
    var left = el("span");
    left.textContent = relativeDate(job.posted);
    if (job.salary) {
      left.appendChild(document.createTextNode(" · "));
      left.appendChild(el("span", "salary", job.salary));
    }
    foot.appendChild(left);

    var right = el("span");
    right.appendChild(el("span", "muted", job.source_label || job.source));
    if (link) {
      var apply = el("a", "apply", t("applied") + " ↗");
      apply.href = link;
      apply.target = "_blank";
      apply.rel = rel;
      right.appendChild(document.createTextNode(" · "));
      right.appendChild(apply);
    }
    foot.appendChild(right);
    node.appendChild(foot);

    return node;
  }

  function render() {
    var filtered = sorted(state.jobs.filter(matches));
    var shown = filtered.slice(0, state.page * PAGE_SIZE);
    var grid = $("grid");
    grid.innerHTML = "";
    shown.forEach(function (job) { grid.appendChild(card(job)); });

    $("resultsTitle").textContent = t("results")(number(filtered.length));
    $("resultsHint").textContent = filtered.length
      ? t("resultsHint")(number(shown.length), number(state.jobs.length))
      : "";
    $("empty").hidden = filtered.length > 0;
    $("loadMore").hidden = shown.length >= filtered.length;
  }

  // -------------------------------------------------------------------- events

  function bind() {
    var search = $("search");
    var timer = null;
    search.addEventListener("input", function () {
      clearTimeout(timer);
      var value = search.value.trim().toLowerCase();
      $("clearSearch").hidden = !value;
      timer = setTimeout(function () {
        state.search = value;
        state.page = 1;
        render();
      }, 160);
    });

    $("clearSearch").addEventListener("click", function () {
      search.value = "";
      state.search = "";
      $("clearSearch").hidden = true;
      state.page = 1;
      render();
    });

    [["filterCity", "city"], ["filterCategory", "category"], ["filterSeniority", "seniority"],
     ["filterSource", "source"], ["filterSort", "sort"]].forEach(function (pair) {
      $(pair[0]).addEventListener("change", function (event) {
        state[pair[1]] = event.target.value;
        state.page = 1;
        render();
      });
    });

    $("arrangementChips").addEventListener("click", function (event) {
      var chip = event.target.closest(".chip");
      if (!chip) return;
      document.querySelectorAll("#arrangementChips .chip").forEach(function (node) {
        node.classList.toggle("is-active", node === chip);
      });
      state.arrangement = chip.getAttribute("data-arrangement");
      state.page = 1;
      render();
    });

    function resetAll() {
      state.search = "";
      state.city = state.category = state.seniority = state.source = state.arrangement = "";
      state.sort = "newest";
      state.page = 1;
      $("search").value = "";
      $("clearSearch").hidden = true;
      $("filterCity").value = "";
      $("filterCategory").value = "";
      $("filterSeniority").value = "";
      $("filterSource").value = "";
      $("filterSort").value = "newest";
      document.querySelectorAll("#arrangementChips .chip").forEach(function (node) {
        node.classList.toggle("is-active", node.getAttribute("data-arrangement") === "");
      });
      render();
    }

    $("resetFilters").addEventListener("click", resetAll);
    $("emptyReset").addEventListener("click", resetAll);

    $("loadMore").addEventListener("click", function () {
      state.page += 1;
      render();
    });

    $("langToggle").addEventListener("click", function () {
      state.lang = state.lang === "ar" ? "en" : "ar";
      localStorage.setItem("eji-lang", state.lang);
      applyLanguage();
    });
  }

  // ---------------------------------------------------------------------- boot

  function boot() {
    bind();
    applyLanguage();
    fetch(DATA_URL, { cache: "no-store" })
      .then(function (response) {
        if (!response.ok) throw new Error("HTTP " + response.status);
        return response.json();
      })
      .then(function (payload) {
        state.jobs = payload.jobs || [];
        state.meta = payload;
        renderStats();
        renderSources();
        renderFilters(true);
        render();
      })
      .catch(function (error) {
        console.error(error);
        $("resultsTitle").textContent = t("noData");
        $("grid").innerHTML = "";
      });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
