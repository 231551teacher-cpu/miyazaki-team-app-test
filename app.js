(() => {
  "use strict";
  const $ = (selector) => document.querySelector(selector);
  const screens = {
    home: $("#home-screen"),
    teams: $("#teams-screen"),
    detail: $("#detail-screen")
  };
  let database = { municipalities: [], teams: [] };
  let selectedMunicipality = "";
  let selectedTeam = null;
  let activeFilter = "all";
  let listMode = "municipality";
  let selectedType = "all";

  const typeLabel = (type) => type === "softball" ? "ソフトボール" : "少年野球";

  function makeBall(className, type) {
  const wrap = document.createElement("span");
  wrap.className = className + " ball-art";

  const img = document.createElement("img");
  img.src = type === "softball"
    ? "assets/images/softball.png"
    : "assets/images/baseball.png";

  img.alt = "";
  img.draggable = false;

  wrap.appendChild(img);
  return wrap;
  }

  // ヘッダーの装飾も絵文字ではなく、同じボールイラストに統一
  $(".brand-mark").replaceChildren(makeBall("brand-mark-art", "baseball"));
  const headerBalls = $(".header-balls");
  if (headerBalls) {
    headerBalls.replaceChildren(
      makeBall("decor-ball", "baseball"),
      makeBall("decor-ball", "softball")
    );
  }
  // トップ画面の少年野球・ソフトボールボタンにも画像を表示
  const baseballButtonBall = $("#open-baseball .category-ball");
  if (baseballButtonBall) {
    baseballButtonBall.replaceWith(
      makeBall("category-ball", "baseball")
    );
  }

const softballButtonBall = $("#open-softball .category-ball");
if (softballButtonBall) {
  softballButtonBall.replaceWith(
    makeBall("category-ball", "softball")
  );
}

  function showScreen(name) {
    Object.entries(screens).forEach(([key, el]) => el.classList.toggle("hidden", key !== name));
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  function renderMunicipalities() {
    const map = $("#prefecture-map");
    const list = $("#municipality-list");
    list.innerHTML = "";

    // assets/miyazaki-map-data.js is generated from official GeoJSON by scripts/build_map_from_geojson.py.
    const mapData = window.MIYAZAKI_MAP_DATA;
    if (mapData && Array.isArray(mapData.features) && mapData.features.length) {
      renderGeographicSvg(mapData, map);
      $("#map-status").textContent = "地図上の市町村名をクリック／タップして選択できます。";
    } else {
      map.innerHTML = '<div class="map-loading"><strong>地図データがまだ設定されていません</strong><br>地図上の市町村名から選択できます。<br><small>正確な境界地図の作成方法は README.txt をご覧ください。</small></div>';
      $("#map-status").textContent = "正確な市町村境界SVGを生成すると、この場所に表示されます。";
    }

    database.municipalities.forEach((municipality) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "municipality-chip";
      button.textContent = municipality.name;
      button.addEventListener("click", () => openMunicipality(municipality.name));
      list.appendChild(button);
    });
  }

  function renderGeographicSvg(mapData, mapHost) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", mapData.viewBox || "0 0 700 900");
    svg.setAttribute("role", "group");
    svg.setAttribute("aria-label", "宮崎県市町村境界地図");
    const title = document.createElementNS(ns, "title");
    title.textContent = "宮崎県の市町村を選択";
    svg.appendChild(title);

    mapData.features.forEach((feature) => {
      const path = document.createElementNS(ns, "path");
      path.setAttribute("d", feature.d);
      path.setAttribute("class", "municipality");
      path.setAttribute("tabindex", "0");
      path.setAttribute("role", "button");
      path.setAttribute("aria-label", `${feature.name}を選択`);
      path.dataset.name = feature.name;
      if (database.teams.some(team => team.municipality === feature.name)) path.classList.add("has-teams");
      path.addEventListener("click", () => openMunicipality(feature.name));
      path.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          openMunicipality(feature.name);
        }
      });
      svg.appendChild(path);

      if (feature.label && feature.label.x != null && feature.label.y != null) {
        const label = document.createElementNS(ns, "text");
        label.setAttribute("x", feature.label.x);
        label.setAttribute("y", feature.label.y);
        label.setAttribute("class", "map-label");
        label.textContent = feature.name;
        svg.appendChild(label);
      }
    });
    mapHost.replaceChildren(svg);
  }

  function openMunicipality(name) {
    listMode = "municipality";
    selectedMunicipality = name;
    activeFilter = "all";
    $("#municipality-title").textContent = `${name}のチーム`;
    document.querySelectorAll(".filter-tab").forEach((tab) => {
      const active = tab.dataset.filter === activeFilter;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-selected", String(active));
    });
    renderTeams();
    showScreen("teams");
  }

 
  function openTypeList(type) {
    listMode = "type";
    selectedType = type;
    activeFilter = type;
    renderTeams();
    showScreen("teams");
  }

  function openMaterialsList() {
    listMode = "materials";
    activeFilter = "all";
    renderTeams();
    showScreen("teams");
  }

  function createTeamCard(team) {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "team-card";
    const symbol = makeBall("team-symbol", team.type);
    const info = document.createElement("span");
    info.className = "team-info";
    const title = document.createElement("h3");
    title.textContent = team.name;
    const description = document.createElement("p");
    description.textContent = `${typeLabel(team.type)} · ${team.pdf ? "紹介資料あり" : "紹介資料未登録"}`;
    info.append(title, description);
    const arrow = document.createElement("span");
    arrow.className = "card-arrow";
    arrow.setAttribute("aria-hidden", "true");
    arrow.textContent = "›";
    card.append(symbol, info, arrow);
    card.addEventListener("click", () => openTeam(team));
    return card;
  }

  function renderTeams() {
    const list = $("#team-list");
    const empty = $("#empty-teams");
    const tabs = document.querySelector(".filter-tabs");
    list.innerHTML = "";
    list.classList.remove("is-grouped");

    let visible = [];
    if (listMode === "municipality") {
      $("#municipality-title").textContent = `${selectedMunicipality}のチーム`;
      visible = database.teams.filter(team => team.municipality === selectedMunicipality);
      visible = visible.filter(team => activeFilter === "all" || team.type === activeFilter);
      tabs.classList.remove("hidden");
      document.querySelectorAll(".filter-tab").forEach(tab => {
        const active = tab.dataset.filter === activeFilter;
        tab.classList.toggle("active", active);
        tab.setAttribute("aria-selected", String(active));
      });
      visible.forEach(team => list.appendChild(createTeamCard(team)));
    } else {
      tabs.classList.add("hidden");
      const isMaterials = listMode === "materials";
      $("#municipality-title").textContent = isMaterials ? "紹介資料があるチーム" : `${typeLabel(selectedType)}チーム一覧`;
      visible = database.teams.filter(team => isMaterials ? Boolean((team.pdf || "").trim()) : team.type === selectedType);
      const municipalities = database.municipalities.map(item => item.name);
      list.classList.add("is-grouped");
      municipalities.forEach(name => {
        const teams = visible.filter(team => team.municipality === name);
        if (!teams.length) return;
        const group = document.createElement("section");
        group.className = "municipality-group";
        const heading = document.createElement("h3");
        heading.className = "municipality-group-title";
        heading.textContent = name;
        const cards = document.createElement("div");
        cards.className = "municipality-group-cards";
        teams.forEach(team => cards.appendChild(createTeamCard(team)));
        group.append(heading, cards);
        list.appendChild(group);
      });
    }

    $("#team-count").textContent = `${visible.length}チーム`;
    empty.classList.toggle("hidden", visible.length > 0);
    list.classList.toggle("hidden", visible.length === 0);
    const emptyHeading = empty.querySelector("h3");
    const emptyText = empty.querySelector("p");
    if (listMode === "materials") {
      emptyHeading.textContent = "紹介資料のあるチームはまだありません";
      emptyText.textContent = "PDF・画像などの資料が登録されると、ここに表示されます。";
    } else {
      emptyHeading.textContent = "チーム情報を準備中です";
      emptyText.textContent = "該当するチーム情報は、現在登録されていません。";
    }
  }

  function openTeam(team) {
    selectedTeam = team;
    $("#detail-type").textContent = typeLabel(team.type);
    $("#detail-municipality").textContent = team.municipality;
    $("#detail-name").textContent = team.name;
    const materialPath = (team.pdf || "").trim();
    const extension = materialPath.split(".").pop().toLowerCase();
    const hasMaterial = Boolean(materialPath);
    const isImage = [ "jpg", "jpeg", "png" ].includes(extension);
    const isPdf = extension === "pdf";
    $("#pdf-panel").classList.toggle("hidden", !isPdf);
    $("#image-panel").classList.toggle("hidden", !(hasMaterial && isImage));
    $("#no-pdf").classList.toggle("hidden", hasMaterial && (isPdf || isImage));
    const pdfViewer = $("#pdf-viewer");
    if (isPdf) pdfViewer.src = materialPath;
    else pdfViewer.src = "about:blank";
    if (hasMaterial && isImage) {
      const image = $("#material-image");
      image.src = materialPath;
      image.alt = `${team.name}の紹介資料`;
      $("#image-file-name").textContent = materialPath.split("/").pop();
    } else {
      $("#material-image").removeAttribute("src");
    }
    showScreen("detail");
  }

  $("#open-baseball").addEventListener("click", () => openTypeList("baseball"));
  $("#open-softball").addEventListener("click", () => openTypeList("softball"));
  $("#open-materials").addEventListener("click", openMaterialsList);

  document.querySelectorAll(".filter-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      activeFilter = tab.dataset.filter;
      document.querySelectorAll(".filter-tab").forEach((other) => {
        const active = other === tab;
        other.classList.toggle("active", active);
        other.setAttribute("aria-selected", String(active));
      });
      renderTeams();
    });
  });
  $("#back-home").addEventListener("click", () => showScreen("home"));
  $("#back-home-detail").addEventListener("click", () => showScreen("home"));
  $("#back-teams").addEventListener("click", () => {
    renderTeams();
    showScreen("teams");
  });

  async function init() {
    // JSON fetch may be blocked when opening index.html directly with file://.
    // Embed the same data in app-data.js to make offline startup reliable.
    if (window.MIYAZAKI_APP_DATA) {
      database = window.MIYAZAKI_APP_DATA;
      renderMunicipalities();
      return;
    }
    try {
      const response = await fetch("data/teams.json");
      if (!response.ok) throw new Error("チームデータを読み込めません");
      database = await response.json();
    } catch (error) {
      database = {
        municipalities: [
          "宮崎市","都城市","延岡市","日南市","小林市","日向市","串間市","西都市","えびの市",
          "三股町","高原町","国富町","綾町","高鍋町","新富町","木城町","川南町","都農町","門川町",
          "高千穂町","日之影町","五ヶ瀬町","美郷町","西米良村","諸塚村","椎葉村"
        ].map(name => ({name, type: name.endsWith("市") ? "city" : (name.endsWith("村") ? "village" : "town")})),
        teams: [
          {id:"sample-baseball-01", name:"サンプル少年野球チーム", municipality:"宮崎市", type:"baseball", pdf:""},
          {id:"sample-softball-01", name:"サンプルソフトボールチーム", municipality:"宮崎市", type:"softball", pdf:""}
        ]
      };
    }
    renderMunicipalities();
  }
  init();
})();