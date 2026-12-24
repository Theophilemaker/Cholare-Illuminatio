import { PublicCentre } from '@/components/centre/public';
import { getTx } from '@/lib/server';
export async function generateMetadata() { return { title: (await getTx())('Music Research & Innovation Centre') }; }
export default async function Page({ searchParams }: { searchParams: Promise<Record<string, string | undefined>> }) { return <PublicCentre code="research" q={await searchParams} />; }
