import { Fresh } from "@/components/fresh";
import { Screens } from "@/components/screens";
import { HelpScreen } from "./help-screen";

export default function HelpPage() {
  return (
    <Screens>
      <Fresh>
        <HelpScreen />
      </Fresh>
    </Screens>
  );
}
