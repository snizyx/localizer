// Copyright (c) 2026 Snizyx Software LLC. All rights reserved.
// SPDX-License-Identifier: NCSA

// Starlight route middleware (routeMiddleware in astro.config.mjs). A page's `seoTitle` frontmatter, when it
// has one, replaces its <title> and og:title, the titles that search results and link previews show. The
// page's `title` stays its heading and sidebar label. og:title drops a trailing " | Localizer": link
// previews show the site's name from og:site_name.
import { defineRouteMiddleware } from '@astrojs/starlight/route-data';

export const onRequest = defineRouteMiddleware((context) => {
	const route = context.locals.starlightRoute;
	const seoTitle = route.entry.data.seoTitle;
	if (!seoTitle) return;
	const suffix = ` | ${route.siteTitle}`;
	const ogTitle = seoTitle.endsWith(suffix) ? seoTitle.slice(0, -suffix.length) : seoTitle;
	for (const entry of route.head) {
		if (entry.tag === 'title') entry.content = seoTitle;
		else if (entry.tag === 'meta' && entry.attrs?.property === 'og:title') entry.attrs.content = ogTitle;
	}
});
