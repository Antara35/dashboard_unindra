import React from "react";

interface IconProps {
  className?: string;
}

export function IconDashboard({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg className={className} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden="true">
      <rect x="2.5" y="2.5" width="6" height="6" rx="1" />
      <rect x="11.5" y="2.5" width="6" height="4" rx="1" />
      <rect x="11.5" y="9.5" width="6" height="8" rx="1" />
      <rect x="2.5" y="11.5" width="6" height="6" rx="1" />
    </svg>
  );
}

export function IconReviews({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg className={className} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden="true">
      <path d="M3 4.5A1.5 1.5 0 0 1 4.5 3h11A1.5 1.5 0 0 1 17 4.5v8a1.5 1.5 0 0 1-1.5 1.5H8l-4 3v-3h-.5A1.5 1.5 0 0 1 2 12.5v-8Z" />
      <path d="M6 7h8M6 10h5" strokeLinecap="round" />
    </svg>
  );
}

export function IconPipeline({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg className={className} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden="true">
      <circle cx="4.5" cy="10" r="2" />
      <circle cx="10" cy="4.5" r="2" />
      <circle cx="10" cy="15.5" r="2" />
      <circle cx="15.5" cy="10" r="2" />
      <path d="M6.2 8.7 8.4 6.2M6.2 11.3 8.4 13.8M11.6 6.2l2.2 2.5M11.6 13.8l2.2-2.5" />
    </svg>
  );
}

export function IconReport({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg className={className} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden="true">
      <path d="M5 2.5h6.5L15.5 6.5V17.5H5z" />
      <path d="M11.5 2.5v4h4M7.5 10h5M7.5 13h5" strokeLinecap="round" />
    </svg>
  );
}

export function IconMenu({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg className={className} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden="true">
      <path d="M3 5.5h14M3 10h14M3 14.5h14" strokeLinecap="round" />
    </svg>
  );
}

export function IconClose({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg className={className} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden="true">
      <path d="M5 5l10 10M15 5 5 15" strokeLinecap="round" />
    </svg>
  );
}

export function IconChevron({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg className={className} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden="true">
      <path d="M6 8l4 4 4-4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function IconLogout({ className = "w-4 h-4" }: IconProps) {
  return (
    <svg className={className} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.75" aria-hidden="true">
      <path d="M8 3.5H4.5A1.5 1.5 0 0 0 3 5v10a1.5 1.5 0 0 0 1.5 1.5H8" strokeLinecap="round" />
      <path d="M12.5 6.5 16 10l-3.5 3.5M16 10H7.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
