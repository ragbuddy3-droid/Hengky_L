'use client';

import Link from 'next/link';
import { Anchor, Checkbox, Group, Paper, Text } from '@mantine/core';
import { IconAlertTriangle, IconRefresh } from '@tabler/icons-react';
import { BloomBadge, QuestionStatusBadge, QuestionTypeBadge } from '@/components/common/Badges';
import type { Question } from '@/types/question';

export function QuestionCard({
  question,
  selected,
  onSelectedChange,
}: {
  question: Question;
  selected: boolean;
  onSelectedChange: (selected: boolean) => void;
}) {
  const warnings = question.quality_warnings?.length ?? 0;

  return (
    <Paper p="md" className="hover-surface">
      <Group align="flex-start" wrap="nowrap" gap="sm">
        {/* Di luar link supaya mencentang tidak membuka detail soal */}
        <Checkbox
          mt={2}
          checked={selected}
          onChange={(e) => onSelectedChange(e.currentTarget.checked)}
          aria-label="Pilih soal"
        />
        <Anchor
          component={Link}
          href={`/questions/${question.id}`}
          underline="never"
          c="inherit"
          display="block"
          style={{ flex: 1, minWidth: 0 }}
        >
          <Group justify="space-between" gap="xs" mb="xs">
            <Group gap={6}>
              <QuestionTypeBadge type={question.question_type} />
              <BloomBadge level={question.bloom_level} />
              {question.refinement_count > 0 && (
                <Group gap={2} c="dimmed">
                  <IconRefresh size={12} aria-hidden />
                  <Text size="xs">{question.refinement_count}× perbaikan</Text>
                </Group>
              )}
              {warnings > 0 && (
                <Group gap={2} c="var(--app-warning-text)">
                  <IconAlertTriangle size={12} aria-hidden />
                  <Text size="xs">{warnings} catatan</Text>
                </Group>
              )}
            </Group>
            <QuestionStatusBadge status={question.status} />
          </Group>
          <Text fw={500} lineClamp={2}>
            {question.question_text}
          </Text>
          {question.source_reference && (
            <Text size="xs" c="dimmed" mt={6} truncate>
              {question.source_reference}
            </Text>
          )}
        </Anchor>
      </Group>
    </Paper>
  );
}
