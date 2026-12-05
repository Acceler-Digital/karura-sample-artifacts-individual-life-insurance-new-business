import type { Config } from "@docusaurus/types";
import type * as Preset from "@docusaurus/preset-classic";

const config: Config = {
  title: "[SAMPLE]新契約システム成果物Wiki",
  tagline: "プロジェクト成果物テンプレート",
  url: "http://karura-sample-life-insurance-artifacts.s3-website-ap-northeast-1.amazonaws.com",
  baseUrl: "/",
  // S3 静的ホスティングはクリーンURL(スラッシュなし)を index.html に解決できず
  // 404 になるため、全ルートを /path/ 形式にして /path/index.html を返せるようにする
  trailingSlash: true,
  favicon: "img/favicon.png",
  // リンク切れ・アンカー切れはビルドを失敗させ、壊れたままデプロイされないようにする
  onBrokenLinks: "throw",
  onBrokenAnchors: "throw",
  i18n: {
    defaultLocale: "ja",
    locales: ["ja"],
  },
  markdown: {
    mermaid: true,
    format: "detect",
    hooks: {
      onBrokenMarkdownLinks: "throw",
    },
  },

  presets: [
    [
      "classic",
      {
        docs: {
          path: "docs",
          routeBasePath: "/",
          sidebarPath: "./sidebars.ts",
          exclude: ["**/*.tsv", "**/*.drawio", "**/system-test/**"],
          // ファイル名の先頭の番号(`1.可用性.md`の`1.`等)を並び順の指定と解釈して、文書のidやURLから除く処理を止める。
          // スキルにDocusaurusのための決まり(ファイル名の先頭に数字を置かない)を書かずに済むよう、文書のidは常にdocs/からの相対パスと同じにする
          numberPrefixParser: false,
        },
        blog: false,
      } satisfies Preset.Options,
    ],
  ],


  themes: [
    "@docusaurus/theme-mermaid",
    [
      require.resolve("@easyops-cn/docusaurus-search-local"),
      {
        hashed: true,
        language: ["ja", "en"],
        indexBlog: false,
        docsRouteBasePath: "/",
      },
    ],
  ],

  themeConfig: {
    navbar: {
      title: "[SAMPLE]新契約システム成果物Wiki",
      items: [
        {
          type: "docSidebar",
          sidebarId: "docs",
          label: "Docs",
          position: "left",
        },
      ],
    },
    footer: {
      style: "dark",
      copyright: `© ${new Date().getFullYear()} Acceler Digital LLC. Licensed under Apache License 2.0`,
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
