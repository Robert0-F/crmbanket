import type { UserRole } from '../api'

/** Default post-login route by role (both shells land on calendar). */
export function homePathForRole(_role: UserRole | null | undefined): string {
  void _role
  return '/calendar'
}

export function isOwnerOnlyPath(pathname: string): boolean {
  return (
    pathname.startsWith('/stats') ||
    pathname.startsWith('/employees') ||
    pathname.startsWith('/managers') ||
    pathname.startsWith('/staff-days') ||
    pathname.startsWith('/settings')
  )
}
