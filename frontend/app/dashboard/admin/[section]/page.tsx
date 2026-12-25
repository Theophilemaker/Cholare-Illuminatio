'use client';
import { useParams } from 'next/navigation';
import type { ComponentType } from 'react';
import { RES } from '@/components/admin/config';
import { AlumniAdmin } from '@/components/alumni';
import { AutomationCentre } from '@/components/admin/automation';
import { Emails } from '@/components/admin/emails';
import { Developer } from '@/components/admin/developer';
import { Backups } from '@/components/admin/backups';
import { Storage } from '@/components/admin/storage';
import { SecurityCentre } from '@/components/admin/security';
import { FormBuilder } from '@/components/custom-forms';
import { Evaluations } from '@/components/evaluations';
import { FollowUp } from '@/components/followup';
import { GuestbookAdmin } from '@/components/guestbook';
import { Languages } from '@/components/admin/languages';
import { Members, Staff } from '@/components/admin/people';
import { Resource } from '@/components/admin/resource';
import { Activity, AISettings, Design, EventsAdmin, Greetings, MediaLibrary, Messages, Reports, System } from '@/components/admin/sections';
import { Placement } from '@/components/groups';
import { ThemeAdmin } from '@/components/admin/themes';
import { useUser } from '@/components/session';
import { Notice, useTx } from '@/components/ui';

const PAGES: Record<string, [string, ComponentType]> = {
  emails: ['content.manage', Emails], design: ['content.manage', Design], media: ['media.manage', MediaLibrary], members: ['members.view', Members], users: ['users.manage', Staff], messages: ['submissions.manage', Messages], reports: ['reports.view', Reports],
  events: ['events.manage', EventsAdmin], evaluations: ['events.manage', Evaluations], security: ['audit.view', SecurityCentre], backups: ['developer.manage', Backups], storage: ['developer.manage', Storage], languages: ['translations.manage', Languages], guestbook: ['submissions.manage', GuestbookAdmin], ai: ['ai.configure', AISettings], system: ['settings.manage', System], activity: ['audit.view', Activity], greetings: ['birthdays.manage', Greetings], alumni: ['alumni.manage', AlumniAdmin], automation: ['automation.manage', AutomationCentre], developer: ['developer.manage', Developer], followup: ['members.follow', FollowUp], placement: ['families.manage', Placement], themes: ['themes.manage', ThemeAdmin], 'form-builder': ['forms.manage', FormBuilder],
};
const ANY: Record<string, string[]> = { placement: ['families.manage', 'sections.manage'] };
const NEED: Record<string, string> = { pages: 'content.manage', news: 'news.manage', faqs: 'news.manage', leaders: 'news.manage', songs: 'music.manage', videos: 'music.manage', families: 'families.manage', sections: 'sections.manage', history: 'history.manage', streams: 'events.manage' };

export default function Section() { const tx = useTx();
  const { section } = useParams<{ section: string }>(); const { can } = useUser();
  const need = PAGES[section]?.[0] ?? NEED[section];
  if (!need) return <Notice kind="bad">{tx('This page does not exist.')}</Notice>;
  if (!can(need) && !ANY[section]?.some(can)) return <Notice kind="bad">{tx('Your role does not allow this page. Ask the President or the Admin.')}</Notice>;
  if (PAGES[section]) { const C = PAGES[section][1]; return <C />; }
  return <Resource key={section} r={RES[section]} />;
}
