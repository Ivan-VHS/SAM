<?php
declare(strict_types=1);

namespace Dak\AutoMerge\v10;

final class WebhookArbiter
{
    public function shouldAutoMergeFleetPr(bool $isDraft, bool $isBot, bool $isConventional): bool
    {
        return !$isDraft && ($isBot || $isConventional);
    }
}
