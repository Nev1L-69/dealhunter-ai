import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { twMerge } from "tailwind-merge";

// shadcn/ui button, adapted for DealHunter's color tokens.
const buttonVariants = cva(
  "btn inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-lg font-medium disabled:opacity-50 disabled:pointer-events-none transition-colors",
  {
    variants: {
      variant: {
        default: "primary",
        outline: "outline-btn",
        ghost: "ghost",
        destructive: "danger",
      },
      size: { default: "h-10 px-4", icon: "h-9 w-9", sm: "h-8 px-3" },
    },
    defaultVariants: { variant: "default", size: "default" },
  },
);
function Button({
  asChild = false,
  className,
  variant,
  size,
  ...props
}: React.ComponentProps<"button"> &
  VariantProps<typeof buttonVariants> & { asChild?: boolean }) {
  const Component = asChild ? Slot : "button";
  return (
    <Component
      data-slot="button"
      className={twMerge(buttonVariants({ variant, size }), className)}
      {...props}
    />
  );
}
export { Button, buttonVariants };
