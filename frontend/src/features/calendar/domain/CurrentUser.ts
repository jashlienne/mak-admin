export interface CurrentUserDto {
  name: string;
  groups: string[];
  is_superuser: boolean;
}

export class CurrentUser {
  static readonly anonymous = new CurrentUser("", [], false);

  private constructor(readonly name: string, readonly groups: string[], readonly isSuperuser: boolean) {}

  static fromDto(dto: CurrentUserDto): CurrentUser {
    return new CurrentUser(dto.name, dto.groups, dto.is_superuser);
  }

  get initial(): string {
    return (this.name[0] ?? "?").toUpperCase();
  }

  /** Labels shown under the name: superuser first, then every group. */
  get labels(): string[] {
    const labels = [...(this.isSuperuser ? ["Superuser"] : []), ...this.groups];
    return labels.length > 0 ? labels : ["No group"];
  }
}