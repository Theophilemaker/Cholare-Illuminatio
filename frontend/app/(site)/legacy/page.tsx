import { PublicCentre } from '@/components/centre/public';
import { getTx } from '@/lib/server';
export async function generateMetadata() { return { title: (await getTx())('Illuminatio Alumni Legacy Centre') }; }
export default async function Page({ searchParams }: { searchParams: Promise<Record<string, string | undefined>> }) { return <PublicCentre code="legacy" q={await searchParams} />; }
