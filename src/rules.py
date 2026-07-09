class RuleEngine:
    def __init__(self, speed_limit=60):
        self.speed_limit = speed_limit
        self.violations  = {}

    def check(self, track_id, vehicle_type, speed, has_helmet):
        offences = []
        if speed is not None and speed > self.speed_limit:
            spd = round(float(speed), 1)
            offences.append(
                f"Overspeeding ({spd} km/h > {self.speed_limit} km/h)")
        if vehicle_type =="motorcycle" and not has_helmet:
            offences.append("No Helmet")
        if offences:
            tid = int(track_id)
            if tid not in self.violations:
                self.violations[tid] = {
                    "vehicle_type":    vehicle_type,
                    "speed":           round(float(speed), 1) if speed else None,
                    "offences":        offences,
                    "plate_text":      None,
                    "plate_crop_path": None,
                    "crop_path":       None,
                }
            return True
        return False

    def add_plate(self, track_id, plate_text, crop_path):
        tid = int(track_id)
        if tid in self.violations:
            self.violations[tid]["plate_text"]      = plate_text
            self.violations[tid]["plate_crop_path"] = crop_path

    def add_crop(self, track_id, crop_path):
        tid = int(track_id)
        if tid in self.violations:
            self.violations[tid]["crop_path"] = crop_path

    def report(self):
        return self.violations