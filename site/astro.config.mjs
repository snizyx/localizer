// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import sitemap from '@astrojs/sitemap';

// Pages kept out of search engines. Each one is also marked noindex in its frontmatter, and
// scripts/check-seo.py fails the build when a noindex page is in the sitemap or an indexable one is missing.
const NOINDEX = ['/welcome/', '/installed/'];

const OG_IMAGE_ALT = 'Localizer: your CLI, in your users’ language. A terminal shows taskctl --help printed in Japanese.';

// Published at https://locale.dev by .github/workflows/site.yml.
export default defineConfig({
	site: 'https://locale.dev',
	trailingSlash: 'always',
	integrations: [
		starlight({
			title: 'Localizer',
			description:
				'Translate a CLI’s help, flags, messages and errors with AI, kept in sync through pull requests. One line for Cobra, kong, urfave/cli, Typer, Click or argparse.',
			logo: { src: './src/assets/logo.svg' },
			head: [
				{ tag: 'link', attrs: { rel: 'icon', href: '/favicon.ico', sizes: '16x16 32x32 48x48' } },
				{ tag: 'link', attrs: { rel: 'icon', href: '/favicon-32.png', type: 'image/png', sizes: '32x32' } },
				{ tag: 'link', attrs: { rel: 'apple-touch-icon', href: '/apple-touch-icon.png' } },
				// The social image, shared by every page; scripts/images.py regenerates it.
				{ tag: 'meta', attrs: { property: 'og:image', content: 'https://locale.dev/og.png' } },
				{ tag: 'meta', attrs: { property: 'og:image:type', content: 'image/png' } },
				{ tag: 'meta', attrs: { property: 'og:image:width', content: '1200' } },
				{ tag: 'meta', attrs: { property: 'og:image:height', content: '630' } },
				{ tag: 'meta', attrs: { property: 'og:image:alt', content: OG_IMAGE_ALT } },
				{ tag: 'meta', attrs: { name: 'twitter:image', content: 'https://locale.dev/og.png' } },
				{ tag: 'meta', attrs: { name: 'twitter:image:alt', content: OG_IMAGE_ALT } },
			],
			// A page's `seoTitle` frontmatter becomes its <title> and og:title.
			routeMiddleware: './src/route-data.ts',
			social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/snizyx/localizer' }],
			editLink: { baseUrl: 'https://github.com/snizyx/localizer/edit/main/site/' },
			customCss: ['./src/styles/custom.css'],
			components: { Footer: './src/components/Footer.astro' },
			sidebar: [
				{ label: 'Start here', items: ['getting-started', 'how-it-works', 'pricing', 'agents'] },
				{
					label: 'Guides',
					items: ['guides/integration', 'guides/kong', 'guides/urfave', 'guides/github-action', 'guides/github-app', 'guides/testing'],
				},
				{ label: 'Reference', items: ['reference/configuration', 'reference/catalogs', 'reference/runtime'] },
				{ label: 'More', items: ['security', 'faq'] },
			],
		}),
		// Starlight adds this integration itself unless the config has one; this one leaves the NOINDEX pages
		// (after the checkout and after installing the App) out of the sitemap.
		sitemap({ filter: (page) => !NOINDEX.includes(new URL(page).pathname) }),
	],
});
