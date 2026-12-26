import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { docsLoader } from '@astrojs/starlight/loaders';
import { docsSchema } from '@astrojs/starlight/schema';

export const collections = {
	docs: defineCollection({
		loader: docsLoader(),
		schema: docsSchema({
			extend: z.object({
				// The page's title in search results and link previews (<title> and og:title), for a page whose
				// heading alone says too little there. src/route-data.ts applies it; keep it to 60 characters.
				seoTitle: z.string().optional(),
			}),
		}),
	}),
};
