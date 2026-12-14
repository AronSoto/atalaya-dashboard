import { AccountMenu } from "@/components/dashboard/account-menu";
import { HealthChip } from "@/components/dashboard/sidebar";
import { Logo } from "@/components/ui/logo";

export function MobileHeader() {
  return (
    <header className="border-line bg-surface flex h-14 flex-none items-center gap-3 border-b px-4 lg:hidden">
      <Logo />
      <div className="ml-auto">
        <HealthChip compact />
      </div>
      <div className="w-auto">
        <AccountMenu placement="bottom" />
      </div>
    </header>
  );
}
