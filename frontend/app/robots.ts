import type { MetadataRoute } from 'next';
const url = process.env.SITE_URL || 'http://localhost:3000';
export default function robots(): MetadataRoute.Robots {
  return { rules: { userAgent: '*', allow: '/', disallow: ['/dashboard', '/api/'] }, sitemap: `${url}/sitemap.xml` };
}
