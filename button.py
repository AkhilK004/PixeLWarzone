import pygame

# Button class
class Button:
    def __init__(self, x, y, image, scale):
        width = image.get_width()
        height = image.get_height()
        self.image = pygame.transform.scale(image, (int(width * scale), int(height * scale)))
        self.rect = self.image.get_rect()
        self.rect.topleft = (x, y)
        self.clicked = False

    def draw(self, surface):
        action = False
        pos = pygame.mouse.get_pos()

        # Check if mouse is hovering
        hovering = self.rect.collidepoint(pos)
        image_to_draw = self.image.copy()

        # --- Hover border glow ---
        if hovering:
            # Create a glow border
            glow_surface = pygame.Surface((self.rect.width + 6, self.rect.height + 6), pygame.SRCALPHA)
            pygame.draw.rect(
                glow_surface,
                (255, 255, 150, 255),
                glow_surface.get_rect(),
                border_radius=12,
                width=6  # border thickness
            )

            # Center the glow around the button
            glow_rect = glow_surface.get_rect(center=self.rect.center)
            surface.blit(glow_surface, glow_rect.topleft)

        # Draw the button image
        surface.blit(image_to_draw, (self.rect.x, self.rect.y))

        # --- Click detection ---
        if hovering and pygame.mouse.get_pressed()[0] == 1 and not self.clicked:
            self.clicked = True
            action = True

        if pygame.mouse.get_pressed()[0] == 0:
            self.clicked = False

        return action
